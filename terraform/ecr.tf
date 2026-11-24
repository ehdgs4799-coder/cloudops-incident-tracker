resource "aws_ecr_repository" "api" {
  name                 = "${local.name_prefix}-api"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false
  tags = {
    Name    = "${local.name_prefix}-api"
    Project = local.name_prefix
  }
}
