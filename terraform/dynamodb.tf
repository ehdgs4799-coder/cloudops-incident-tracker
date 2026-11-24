resource "aws_dynamodb_table" "incidents" {
  name         = local.incidents_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incidentId"

  attribute {
    name = "incidentId"
    type = "S"
  }

  tags = {
    Name    = local.incidents_table_name
    Project = local.name_prefix
  }
}
