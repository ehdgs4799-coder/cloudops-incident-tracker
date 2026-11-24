terraform {
  backend "s3" {
    bucket       = "cloudops-state-dev"
    key          = "cloudops-iac/dev/terraform.tfstate"
    region       = "ap-northeast-2"
    encrypt      = true
    use_lockfile = true
  }
}
