data "aws_vpc" "existing" {
  id = var.vpc_id
}

data "aws_caller_identity" "current" {}
