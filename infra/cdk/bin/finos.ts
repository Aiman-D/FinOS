#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { FinosFoundationStack } from "../lib/finos-foundation-stack";

const app = new cdk.App();

new FinosFoundationStack(app, "FinosFoundationStack", {
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION ?? "ap-south-1"
  },
  description: "Foundation AWS infrastructure for FinOS autonomous financial co-pilot."
});
