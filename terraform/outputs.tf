output "app_server_ip" {
  value = aws_eip.app.public_ip
}

output "app_url" {
  value = "http://${aws_eip.app.public_ip}:8081"
}

output "grafana_url" {
  value = "http://${aws_eip.app.public_ip}:3000"
}

output "prometheus_url" {
  value = "http://${aws_eip.app.public_ip}:9090"
}

output "ansible_command" {
  value = "ansible-playbook -i \"${aws_eip.app.public_ip},\" -u ubuntu --private-key ~/YOUR_KEY.pem ../ansible/site.yml"
}
