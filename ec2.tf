resource "aws_instance" "lavan_ec2" {
  ami           = "ami-0360c520857e3138f"
  instance_type = "t3.micro"
  associate_public_ip_address = true
  vpc_security_group_ids = [ aws_security_group.fastapi_sg.id]
  key_name = "tflavan1"

  tags = {
    Name = "terraform demo"
  }
}
#security group

resource "aws_security_group" "fastapi_sg" {
  name        = "fastapi_sg"
  description = "Allow HTTP/HTTPS inbound traffic"
  vpc_id      = "vpc-00c273c0eb46cff12"

  ingress {
    description = "Allow HTTP"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Allow HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Allow HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "fastapi_sg"
  }
}
