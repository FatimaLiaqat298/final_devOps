variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 size for the app server (minikube + monitoring needs 8 GB RAM)"
  type        = string
  default     = "t3.large"
}

variable "key_name" {
  description = "Name of an existing EC2 key pair (the .pem you already use)"
  type        = string
}

variable "allowed_cidr" {
  description = "Who may reach the server. Use your own IP/32 if you can."
  type        = string
  default     = "0.0.0.0/0"
}
