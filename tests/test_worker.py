from unittest.mock import MagicMock, patch

from finos.push.evaluator import evaluate_user, vercel_cron_handler
from finos.worker import run_nightly_evals


@patch("finos.worker.redis_client")
@patch("finos.worker.get_session")
@patch("finos.worker.evaluate_user")
def test_worker_run_nightly_evals(mock_eval_user, mock_get_session, mock_redis):
    mock_redis.set.return_value = True
    mock_user = MagicMock()
    mock_user.email = "demo@finos.ai"

    mock_session = MagicMock()
    mock_session.exec.return_value.all.return_value = [mock_user]
    mock_get_session.return_value = iter([mock_session])

    run_nightly_evals()
    mock_eval_user.assert_called_once_with("demo@finos.ai")
    mock_redis.delete.assert_called_once_with("finos_nightly_eval_lock")


@patch("finos.worker.redis_client")
@patch("finos.worker.get_session")
@patch("finos.worker.evaluate_user")
def test_worker_run_nightly_evals_redis_error_fallback(mock_eval_user, mock_get_session, mock_redis):
    # Simulate redis connection error
    mock_redis.set.side_effect = ConnectionError("Connection refused")
    mock_user = MagicMock()
    mock_user.email = "demo@finos.ai"

    mock_session = MagicMock()
    mock_session.exec.return_value.all.return_value = [mock_user]
    mock_get_session.return_value = iter([mock_session])

    # Should not crash, should fall back to running standalone
    run_nightly_evals()
    mock_eval_user.assert_called_once_with("demo@finos.ai")


@patch("finos.push.evaluator.compute_drift")
@patch("finos.push.evaluator.get_emis")
@patch("finos.push.evaluator.credit_utilisation")
@patch("finos.push.evaluator.detect_anomaly")
@patch("finos.push.evaluator.build_graph")
@patch("finos.push.evaluator.send_whatsapp")
@patch("finos.push.evaluator.send_telegram")
def test_evaluate_user_with_triggers(
    mock_telegram,
    mock_whatsapp,
    mock_build_graph,
    mock_detect_anomaly,
    mock_credit_utilisation,
    mock_get_emis,
    mock_compute_drift,
):
    from decimal import Decimal

    # 1. Trigger portfolio drift (> 5%)
    drift = MagicMock()
    drift.ticker = "HDFCBANK"
    drift.drift_pct = Decimal("8.5")
    mock_compute_drift.return_value = [drift]

    # 2. No EMI due soon
    mock_get_emis.return_value = []

    # 3. Credit card utilisation safe
    cu = MagicMock()
    cu.utilisation_pct = Decimal("15.0")
    mock_credit_utilisation.return_value = cu

    # 4. No anomalies
    mock_detect_anomaly.return_value = []

    # Mock Graph response
    mock_graph = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = "HDFCBANK is 8.5% over target. Consider rebalancing."
    mock_graph.invoke.return_value = {"messages": [mock_msg]}
    mock_build_graph.return_value = mock_graph

    result = evaluate_user("test_user@finos.ai")

    assert result == "HDFCBANK is 8.5% over target. Consider rebalancing."
    mock_whatsapp.assert_called_once()
    mock_telegram.assert_called_once()


@patch("finos.db.engine.get_session")
@patch("finos.push.evaluator.evaluate_user")
def test_vercel_cron_handler(mock_eval_user, mock_get_session):
    mock_user = MagicMock()
    mock_user.email = "cron_user@finos.ai"

    mock_session = MagicMock()
    mock_session.exec.return_value.all.return_value = [mock_user]
    mock_get_session.return_value = iter([mock_session])

    res = vercel_cron_handler()
    assert res["status"] == "success"
    mock_eval_user.assert_called_once_with("cron_user@finos.ai")
