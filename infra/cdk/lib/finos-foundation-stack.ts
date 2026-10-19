import * as path from "path";
import * as cdk from "aws-cdk-lib";
import { Duration, RemovalPolicy, Stack } from "aws-cdk-lib";
import type { StackProps } from "aws-cdk-lib";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as logs from "aws-cdk-lib/aws-logs";
import * as rds from "aws-cdk-lib/aws-rds";
import * as redshiftserverless from "aws-cdk-lib/aws-redshiftserverless";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as secretsmanager from "aws-cdk-lib/aws-secretsmanager";
import * as sns from "aws-cdk-lib/aws-sns";
import { Construct } from "constructs";

const APP_NAME = "finos";

export class FinosFoundationStack extends Stack {
  public constructor(scope: Construct, id: string, props?: StackProps) {
    super(scope, id, props);

    const vpc = new ec2.Vpc(this, "Vpc", {
      ipAddresses: ec2.IpAddresses.cidr("10.42.0.0/16"),
      maxAzs: 2,
      natGateways: 1,
      subnetConfiguration: [
        {
          cidrMask: 24,
          name: "public",
          subnetType: ec2.SubnetType.PUBLIC
        },
        {
          cidrMask: 24,
          name: "private-egress",
          subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS
        },
        {
          cidrMask: 24,
          name: "isolated-data",
          subnetType: ec2.SubnetType.PRIVATE_ISOLATED
        }
      ]
    });

    const dataSecurityGroup = new ec2.SecurityGroup(this, "DataSecurityGroup", {
      vpc,
      allowAllOutbound: false,
      description: "Restricts database access to FinOS application workloads."
    });

    const lambdaSecurityGroup = new ec2.SecurityGroup(this, "LambdaSecurityGroup", {
      vpc,
      allowAllOutbound: true,
      description: "Network boundary for FinOS agent runner Lambdas."
    });

    dataSecurityGroup.addIngressRule(
      lambdaSecurityGroup,
      ec2.Port.tcp(5432),
      "Allow agent Lambdas to reach RDS PostgreSQL."
    );
    dataSecurityGroup.addIngressRule(
      lambdaSecurityGroup,
      ec2.Port.tcp(5439),
      "Allow agent Lambdas to reach Redshift Serverless."
    );

    const auditBucket = new s3.Bucket(this, "AuditBucket", {
      bucketName: `${APP_NAME}-audit-${this.account}-${this.region}`,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      enforceSSL: true,
      lifecycleRules: [
        {
          abortIncompleteMultipartUploadAfter: Duration.days(7),
          enabled: true,
          transitions: [
            {
              storageClass: s3.StorageClass.INFREQUENT_ACCESS,
              transitionAfter: Duration.days(30)
            }
          ]
        }
      ],
      removalPolicy: RemovalPolicy.RETAIN,
      versioned: true
    });

    const jwtSecret = new secretsmanager.Secret(this, "JwtSigningSecret", {
      description: "JWT signing secret for FinOS API authentication.",
      generateSecretString: {
        excludePunctuation: true,
        passwordLength: 48
      },
      secretName: `${APP_NAME}/auth/jwt-signing-secret`
    });

    const twilioSecret = new secretsmanager.Secret(this, "TwilioSecret", {
      description: "Twilio WhatsApp Business API credentials for FinOS urgent alerts.",
      generateSecretString: {
        generateStringKey: "authToken",
        secretStringTemplate: JSON.stringify({
          accountSid: "replace-me",
          fromWhatsAppNumber: "replace-me"
        })
      },
      secretName: `${APP_NAME}/push/twilio`
    });

    const memoryDatabase = new rds.DatabaseInstance(this, "MemoryDatabase", {
      allocatedStorage: 100,
      backupRetention: Duration.days(7),
      credentials: rds.Credentials.fromGeneratedSecret("finos_memory_admin", {
        secretName: `${APP_NAME}/rds/memory-admin`
      }),
      databaseName: "finos_memory",
      deletionProtection: true,
      enablePerformanceInsights: true,
      engine: rds.DatabaseInstanceEngine.postgres({
        version: rds.PostgresEngineVersion.VER_16_3
      }),
      instanceType: ec2.InstanceType.of(ec2.InstanceClass.T4G, ec2.InstanceSize.MEDIUM),
      maxAllocatedStorage: 500,
      multiAz: false,
      publiclyAccessible: false,
      removalPolicy: RemovalPolicy.RETAIN,
      securityGroups: [dataSecurityGroup],
      storageEncrypted: true,
      vpc,
      vpcSubnets: {
        subnetType: ec2.SubnetType.PRIVATE_ISOLATED
      }
    });

    const redshiftDefaultRole = this.createRedshiftDefaultRole(auditBucket);

    const redshiftNamespace = new redshiftserverless.CfnNamespace(this, "RedshiftNamespace", {
      adminUsername: "finos_admin",
      dbName: "finos",
      namespaceName: `${APP_NAME}-warehouse`,
      defaultIamRoleArn: redshiftDefaultRole.roleArn,
      iamRoles: [redshiftDefaultRole.roleArn],
      manageAdminPassword: true
    });
    const redshiftAdminSecretArn = cdk.Fn.getAtt(
      redshiftNamespace.logicalId,
      "Namespace.AdminPasswordSecretArn"
    ).toString();

    const redshiftWorkgroup = new redshiftserverless.CfnWorkgroup(this, "RedshiftWorkgroup", {
      baseCapacity: 8,
      enhancedVpcRouting: true,
      namespaceName: redshiftNamespace.namespaceName,
      publiclyAccessible: false,
      securityGroupIds: [dataSecurityGroup.securityGroupId],
      subnetIds: vpc.isolatedSubnets.map((subnet) => subnet.subnetId),
      workgroupName: `${APP_NAME}-warehouse-wg`
    });
    redshiftWorkgroup.addDependency(redshiftNamespace);

    const pushTopic = new sns.Topic(this, "PushTopic", {
      displayName: "FinOS push notification fanout",
      topicName: `${APP_NAME}-push-events`
    });

    const agentRunnerRole = new iam.Role(this, "AgentRunnerRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
      description: "Execution role for FinOS agent runner Lambda functions.",
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName("service-role/AWSLambdaBasicExecutionRole"),
        iam.ManagedPolicy.fromAwsManagedPolicyName("service-role/AWSLambdaVPCAccessExecutionRole")
      ]
    });

    auditBucket.grantReadWrite(agentRunnerRole);
    jwtSecret.grantRead(agentRunnerRole);
    twilioSecret.grantRead(agentRunnerRole);
    memoryDatabase.secret?.grantRead(agentRunnerRole);
    pushTopic.grantPublish(agentRunnerRole);

    agentRunnerRole.addToPolicy(
      new iam.PolicyStatement({
        actions: ["redshift-data:ExecuteStatement", "redshift-data:DescribeStatement", "redshift-data:GetStatementResult"],
        resources: ["*"]
      })
    );
    agentRunnerRole.addToPolicy(
      new iam.PolicyStatement({
        actions: ["secretsmanager:DescribeSecret", "secretsmanager:GetSecretValue"],
        resources: [redshiftAdminSecretArn]
      })
    );

    const agentRunnerLogGroup = new logs.LogGroup(this, "AgentRunnerLogGroup", {
      logGroupName: `/aws/lambda/${APP_NAME}-agent-runner`,
      removalPolicy: RemovalPolicy.RETAIN,
      retention: logs.RetentionDays.ONE_MONTH
    });

    const agentRunner = new lambda.Function(this, "AgentRunnerFunction", {
      architecture: lambda.Architecture.ARM_64,
      code: lambda.Code.fromAsset(path.join(__dirname, "../lambda/agent-runner")),
      description: "Foundation Lambda entrypoint for scheduled and threshold-triggered FinOS agent runs.",
      environment: {
        AUDIT_BUCKET_NAME: auditBucket.bucketName,
        MEMORY_DB_SECRET_ARN: memoryDatabase.secret?.secretArn ?? "",
        PUSH_TOPIC_ARN: pushTopic.topicArn,
        REDSHIFT_SECRET_ARN: redshiftAdminSecretArn,
        REDSHIFT_WORKGROUP_NAME: redshiftWorkgroup.workgroupName ?? `${APP_NAME}-warehouse-wg`,
        TWILIO_SECRET_ARN: twilioSecret.secretArn
      },
      handler: "index.handler",
      logGroup: agentRunnerLogGroup,
      memorySize: 1024,
      role: agentRunnerRole,
      runtime: lambda.Runtime.PYTHON_3_11,
      securityGroups: [lambdaSecurityGroup],
      timeout: Duration.minutes(5),
      tracing: lambda.Tracing.ACTIVE,
      vpc,
      vpcSubnets: {
        subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS
      }
    });

    const agentEventBus = new events.EventBus(this, "AgentEventBus", {
      eventBusName: `${APP_NAME}-agent-events`
    });

    new events.Rule(this, "NightlyFoundationRule", {
      description: "Foundation nightly trigger for FinOS agent runner. Agent-specific crons are added in Phase 4.",
      enabled: true,
      schedule: events.Schedule.cron({ minute: "30", hour: "18" }),
      targets: [
        new targets.LambdaFunction(agentRunner, {
          event: events.RuleTargetInput.fromObject({
            triggered_by: "cron",
            scope: "foundation-nightly"
          })
        })
      ]
    });

    new cdk.CfnOutput(this, "AuditBucketName", {
      value: auditBucket.bucketName
    });
    new cdk.CfnOutput(this, "AgentEventBusName", {
      value: agentEventBus.eventBusName
    });
    new cdk.CfnOutput(this, "AgentRunnerFunctionName", {
      value: agentRunner.functionName
    });
    new cdk.CfnOutput(this, "MemoryDatabaseEndpoint", {
      value: memoryDatabase.instanceEndpoint.hostname
    });
    new cdk.CfnOutput(this, "PushTopicArn", {
      value: pushTopic.topicArn
    });
    new cdk.CfnOutput(this, "RedshiftWorkgroupName", {
      value: redshiftWorkgroup.workgroupName ?? `${APP_NAME}-warehouse-wg`
    });
  }

  private createRedshiftDefaultRole(auditBucket: s3.IBucket): iam.Role {
    const role = new iam.Role(this, "RedshiftDefaultRole", {
      assumedBy: new iam.ServicePrincipal("redshift.amazonaws.com"),
      description: "Default IAM role for FinOS Redshift COPY/UNLOAD access to the audit bucket."
    });

    auditBucket.grantReadWrite(role);

    return role;
  }
}
