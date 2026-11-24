provider "aws" {
  region = "ap-northeast-2"

  assume_role {
    role_arn     = "arn:aws:iam::060119698686:role/CloudOpsTerraformProvisionRole"
    session_name = "cloudops-terraform"
  }
}
