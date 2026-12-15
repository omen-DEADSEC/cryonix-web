# Monthly budget alarm to Slack: AWS Budgets -> SNS topic -> Lambda -> Slack incoming webhook.
# Usage is counted BEFORE credits; otherwise credits would hide all spending and the alarm would
# never fire while the Free-plan credits last.

resource "aws_sns_topic" "budget" {
  name = "${var.project}-budget-alerts"
}

data "aws_iam_policy_document" "budget_topic" {
  statement {
    sid       = "AllowBudgetsToPublish"
    actions   = ["SNS:Publish"]
    resources = [aws_sns_topic.budget.arn]
    principals {
      type        = "Service"
      identifiers = ["budgets.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

resource "aws_sns_topic_policy" "budget" {
  arn    = aws_sns_topic.budget.arn
  policy = data.aws_iam_policy_document.budget_topic.json
}

resource "aws_budgets_budget" "monthly" {
  name         = "${var.project}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  cost_types {
    include_credit = false
    include_refund = false
  }

  dynamic "notification" {
    for_each = [50, 80, 100]
    content {
      comparison_operator       = "GREATER_THAN"
      threshold                 = notification.value
      threshold_type            = "PERCENTAGE"
      notification_type         = "ACTUAL"
      subscriber_sns_topic_arns = [aws_sns_topic.budget.arn]
    }
  }

  notification {
    comparison_operator       = "GREATER_THAN"
    threshold                 = 100
    threshold_type            = "PERCENTAGE"
    notification_type         = "FORECASTED"
    subscriber_sns_topic_arns = [aws_sns_topic.budget.arn]
  }

  depends_on = [aws_sns_topic_policy.budget]
}

# ---------- Lambda that forwards alerts to Slack ----------
data "archive_file" "budget_to_slack" {
  type        = "zip"
  source_file = "${path.module}/lambda/budget_to_slack.py"
  output_path = "${path.module}/.build/budget_to_slack.zip"
}

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "budget_to_slack" {
  name               = "${var.project}-budget-to-slack"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role_policy_attachment" "budget_to_slack_logs" {
  role       = aws_iam_role.budget_to_slack.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_cloudwatch_log_group" "budget_to_slack" {
  name              = "/aws/lambda/${var.project}-budget-to-slack"
  retention_in_days = 14
}

resource "aws_lambda_function" "budget_to_slack" {
  function_name    = "${var.project}-budget-to-slack"
  role             = aws_iam_role.budget_to_slack.arn
  runtime          = "python3.12"
  handler          = "budget_to_slack.handler"
  filename         = data.archive_file.budget_to_slack.output_path
  source_code_hash = data.archive_file.budget_to_slack.output_base64sha256
  timeout          = 10
  memory_size      = 128

  environment {
    variables = {
      SLACK_WEBHOOK_URL = var.slack_webhook_url
      BUDGET_LIMIT_USD  = tostring(var.budget_limit_usd)
    }
  }

  depends_on = [aws_cloudwatch_log_group.budget_to_slack, aws_iam_role_policy_attachment.budget_to_slack_logs]
}

resource "aws_lambda_permission" "sns" {
  statement_id  = "AllowSNS"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.budget_to_slack.function_name
  principal     = "sns.amazonaws.com"
  source_arn    = aws_sns_topic.budget.arn
}

resource "aws_sns_topic_subscription" "budget_to_slack" {
  topic_arn = aws_sns_topic.budget.arn
  protocol  = "lambda"
  endpoint  = aws_lambda_function.budget_to_slack.arn
}
