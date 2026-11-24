resource "aws_lb" "main" {
  name               = "${local.name_prefix}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = ["subnet-0257499f4fb34abc8", "subnet-017f05e8583435216"]
}

resource "aws_lb_target_group" "api" {
  name        = "${local.name_prefix}-api-tg"
  vpc_id      = data.aws_vpc.existing.id
  target_type = "ip"
  protocol    = "HTTP"
  port        = 8000
  health_check {
    path    = "/health"
    matcher = "200"
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  protocol          = "HTTP"
  port              = 80
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api.arn
  }
}
