resource "aws_ecs_cluster" "main" {
  name = "${local.name_prefix}-cluster"
}

resource "aws_ecs_task_definition" "task_def" {
  family                   = "${local.name_prefix}-api"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"

  execution_role_arn = aws_iam_role.ecs_execution.arn
  task_role_arn      = aws_iam_role.ecs_task.arn

  container_definitions = jsonencode([
    {
      name      = "api"
      image     = "${aws_ecr_repository.api.repository_url}:v2"
      essential = true
      portMappings = [{
        containerPort = 8000
        protocol      = "tcp"
      }]

      logConfiguration = {
        logDriver = "awslogs"

        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs_api.name
          "awslogs-region"        = "ap-northeast-2"
          "awslogs-stream-prefix" = "api"
        }
      }

      environment = [{
        name  = "DYNAMODB_TABLE_NAME"
        value = aws_dynamodb_table.incidents.name
      }]
    }
  ])
}

resource "aws_ecs_service" "api" {
  name            = "${local.name_prefix}-api-service"
  cluster         = aws_ecs_cluster.main.arn
  task_definition = aws_ecs_task_definition.task_def.arn
  launch_type      = "FARGATE"
  desired_count   = 1
  network_configuration {
    subnets = ["subnet-0257499f4fb34abc8", "subnet-017f05e8583435216"]

    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = true
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 8000
  }
  depends_on = [aws_lb_listener.http]
}
