# RUNBOOK - Step by step (everything on EC2)

Two servers are used:

- **CI server** = an EC2 you create by hand in Phase 0 (this is the only server you create by hand). Jenkins, SonarQube, Terraform and Ansible run here.
- **App server** = a new EC2 that Terraform creates. Minikube, the app, Prometheus and Grafana run here.

Start with Phase 0, because nothing exists on AWS yet.

Tip to save time: finish Phases 0 and A, then start Phase C (Terraform + Ansible) and do Phases B and D while it runs. Terraform and Ansible spend about 15 minutes just waiting.

The CI server needs at least 2 vCPU and 8 GB RAM (t3.large). SonarQube and Jenkins together will crash on a smaller one.

---

## Phase 0 - Create the CI server and install Docker and Jenkins (about 30 min)

**Step 0.1 - Launch the EC2 instance**
In the EC2 console (region us-east-1) click Launch instance. Name it `ci-server`, choose Ubuntu Server 24.04 LTS, instance type `t3.large`, select your key pair (or create one and download the `.pem`), and set storage to 30 GB gp3.
This is the machine that runs Jenkins, SonarQube, Terraform and Ansible.

**Step 0.2 - Open the ports in its security group**
In Network settings create a security group with inbound TCP rules for ports 22 (SSH), 8080 (Jenkins), 9000 (SonarQube) and 8081 (test app). Source can be `My IP`, or Anywhere for a lab.
Without these rules your browser cannot open Jenkins or SonarQube.

**Step 0.3 - Connect to the server**
Click Connect, EC2 Instance Connect, Connect, as in your labs.
All commands in the next steps run in this terminal.

**Step 0.4 - Install Docker**
```
sudo apt update
sudo apt install -y docker.io
docker --version
```
Docker builds and runs all the containers in this project.
The last command prints the version, which confirms it was installed.

**Step 0.5 - Install Java and Jenkins**
```
sudo apt install -y fontconfig openjdk-21-jre
java -version
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update
sudo apt install -y jenkins
systemctl status jenkins
```
Jenkins needs Java, so Java goes in first, then the Jenkins package source and Jenkins itself.
The status should say `active (running)`. Press `q` to leave the status screen. These are the same commands as in your Jenkins lab notes.

**Step 0.6 - Unlock Jenkins**
```
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```
Open `http://<CI-server-public-IP>:8080` and paste this password.
Click "Install suggested plugins", create your admin user and finish. Take a screenshot of the Jenkins dashboard.

---

## Phase A - Prepare the CI server (about 20 min)

**Step A1 - Open the CI server terminal**
Use EC2 Instance Connect or SSH, as you did in the labs.
All commands below run on the CI server unless stated otherwise.

**Step A2 - Install Docker Compose, Ansible, unzip and AWS CLI**
(Docker itself is already installed from Phase 0.)
```
sudo apt update
sudo apt install -y docker-compose-v2 ansible unzip git
sudo snap install aws-cli --classic
```
Compose runs all three tiers together, Ansible configures the app server, and the AWS CLI gives Terraform access to your account.
If `docker-compose-v2` is not found, run `sudo apt install -y docker-compose` instead. The project works with both.

**Step A3 - Install Terraform**
```
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform
terraform -version
```
This adds HashiCorp's package source and installs Terraform.
The last command prints the version, which confirms it worked.

**Step A4 - Give Terraform your AWS credentials**
```
aws configure
```
Enter an IAM user's Access Key ID and Secret Access Key, region `us-east-1`, output `json`.
Terraform uses these to create resources in your account. If your account blocks IAM users, attach an IAM role to this EC2 instead.

**Step A5 - Let Jenkins use Docker**
```
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins
```
The pipeline runs Docker commands as the `jenkins` user, which needs the docker group.
This is safer than the `chmod 777 docker.sock` shortcut from the lab notes.

**Step A6 - Put your EC2 key where Jenkins can use it**
Upload your `.pem` key to the server (copy and paste its content into `~/mykey.pem` with `nano`), then run:
```
chmod 400 ~/mykey.pem
sudo mkdir -p /var/lib/jenkins/.ssh
sudo cp ~/mykey.pem /var/lib/jenkins/.ssh/devops-key.pem
sudo chown -R jenkins:jenkins /var/lib/jenkins/.ssh
sudo chmod 600 /var/lib/jenkins/.ssh/devops-key.pem
```
Ansible uses this key to log in to the app server, both from your terminal and from Jenkins.
Use the key pair whose name you will give Terraform in Step C2.

**Step A7 - Check the ports are open**
These were opened in Step 0.2 (22, 8080, 9000 and 8081).
If a page does not open later, recheck the security group rules first.

---

## Phase B - Git and GitHub (about 20 min)

**Step B1 - Create an empty repository on GitHub**
On github.com click New repository, name it `devops-todo-project`, and do not add any files.
Also create a Docker Hub account and a Personal Access Token (Account Settings, Personal access tokens) if you don't have one.

**Step B2 - Upload the project to the CI server and set up Git**
Upload the zip (or copy files with `scp`), then:
```
unzip devops-todo-project.zip && cd devops-todo-project
git init -b main
git config --global user.name "Miraye Aziz"
git config --global user.email "your-email@example.com"
```
This turns the folder into a Git repository with `main` as the default branch.
Your name and email appear on each commit.

**Step B3 - Put your own values in the Jenkinsfile**
```
sed -i 's/YOUR_DOCKERHUB_USER/<your-dockerhub-username>/' Jenkinsfile
```
You will set the server IP later in Step E3, after Terraform has created it.

**Step B4 - First commit and push to main**
```
git add .
git commit -m "Initial commit: todo app and DevOps files"
git remote add origin https://github.com/<your-github-user>/devops-todo-project.git
git push -u origin main
```
GitHub asks for a username and a Personal Access Token as the password.
Create the token under GitHub Settings, Developer settings, Personal access tokens.

**Step B5 - Create the dev branch and a feature branch**
```
git checkout -b dev
git push -u origin dev
git checkout -b feature/readme-update
echo "" >> README.md
git add README.md && git commit -m "Update README"
git push -u origin feature/readme-update
```
This gives you main, dev and a feature branch, as the project asks.

**Step B6 - Create a pull request and merge it**
On GitHub click Compare & pull request for `feature/readme-update` and set the base to `dev`.
Add a short description, review the changes, click Merge pull request, then delete the branch.
Take a screenshot of the merged pull request. Finally open a second pull request from `dev` to `main` and merge it. Switch Jenkins to build `main`.

---

## Phase C - Terraform and Ansible (about 40 min, mostly waiting)

**Step C1 - Go to the Terraform folder**
```
cd ~/devops-todo-project/terraform
cp terraform.tfvars.example terraform.tfvars
```
The `tfvars` file holds your own settings, and it is ignored by Git.

**Step C2 - Set your key pair name**
```
nano terraform.tfvars
```
Set `key_name` to the name of your EC2 key pair, the name without `.pem` as shown in the EC2 console.
Optionally set `allowed_cidr` to `"<your-public-ip>/32"` so only you can reach the server.

**Step C3 - Initialize Terraform**
```
terraform init
```
This downloads the AWS plugin that Terraform needs.
It runs in a few seconds and ends with "Terraform has been successfully initialized".

**Step C4 - Preview the plan**
```
terraform plan
```
Terraform lists what it will create: VPC, subnet, internet gateway, route table, security group, EC2 instance and Elastic IP.
Check that it says 8 to add and nothing is destroyed. Take a screenshot.

**Step C5 - Create the infrastructure**
```
terraform apply -auto-approve
```
This builds everything in AWS and takes about 1 to 2 minutes.
At the end it prints `app_server_ip`. Note it down and take a screenshot.

**Step C6 - Test the SSH connection**
```
ssh -i ~/mykey.pem ubuntu@<app_server_ip>
exit
```
Type `yes` to accept the host key. If it connects, the network and key are working.
If it times out, wait one minute for the instance to boot and try again.

**Step C7 - Run Ansible to set up the app server**
```
cd ~/devops-todo-project/ansible
ansible-playbook -i "<app_server_ip>," -u ubuntu --private-key ~/mykey.pem site.yml
```
Ansible installs Docker, kubectl, minikube and Helm, starts minikube, installs Prometheus and Grafana in the `monitoring` namespace, and creates the port-forward services.
It takes 10 to 15 minutes. Keep the terminal open, work on Phases B and D meanwhile, and take a screenshot of the final "PLAY RECAP" with `failed=0`.

---

## Phase D - SonarQube and Jenkins (about 45 min)

**Step D1 - Start SonarQube**
```
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -w vm.max_map_count=262144
docker run -d --name sonarqube --restart unless-stopped -p 9000:9000 \
  -v sonar_data:/opt/sonarqube/data -v sonar_logs:/opt/sonarqube/logs \
  -v sonar_extensions:/opt/sonarqube/extensions sonarqube:community
```
SonarQube needs the kernel setting from the first two lines, otherwise it crashes on start.
It takes about 2 minutes to boot. Check with `docker logs -f sonarqube` until you see "SonarQube is operational".

**Step D2 - Log in and create a token**
Open `http://<CI-server-IP>:9000` and log in with `admin` / `admin`. Set a new password when asked.
Then go to your avatar, My Account, Security, Generate Token, and copy the token. You will paste it into Jenkins next.

**Step D3 - Make the quality gate fail on serious problems**
Go to Quality Gates, click Create, name it `Strict`, and add a condition on Overall Code such as Security Rating worse than A, or high-severity issues greater than 0 (the wording depends on your SonarQube version). Then click Set as Default.
The default gate ("Sonar way") demands 80% test coverage on new code, which would fail every build of this project.

**Step D4 - Add credentials in Jenkins**
Open `http://<CI-server-IP>:8080`, then Manage Jenkins, Credentials, System, Global credentials, Add Credentials.
Add two: (1) kind "Secret text", ID `sonar-token`, value = SonarQube token. (2) kind "Username with password", ID `dockerhub-creds`, username = Docker Hub username, password = Docker Hub access token.
The IDs must match the Jenkinsfile exactly.

**Step D5 - Create the Jenkins pipeline job**
New Item, name `todo-pipeline`, type Pipeline. Under Build Triggers tick "GitHub hook trigger for GITScm polling". Under Pipeline choose "Pipeline script from SCM", SCM Git, your repo URL, branch `*/main`, script path `Jenkinsfile`. Save.
This tells Jenkins to read the pipeline from your repository, as in the lab.

**Step D6 - Add the GitHub webhook**
In your GitHub repo go to Settings, Webhooks, Add webhook.
Payload URL `http://<CI-server-IP>:8080/github-webhook/`, content type `application/json`, save.
After this, every push starts the pipeline automatically.

---

## Phase E - Docker and Compose test (about 20 min)

**Step E1 - Run all three tiers with Compose**
```
cd ~/devops-todo-project
docker compose up -d --build
docker compose ps
```
This builds the frontend and backend images and starts them together with PostgreSQL.
Take a screenshot of the running containers.

**Step E2 - Test the app in the browser**
Open `http://<CI-server-IP>:8081`, add two items and refresh the page.
The items stay after the refresh, which proves all three tiers work together. Take a screenshot.

**Step E3 - Stop Compose and set the app server IP in the Jenkinsfile**
```
docker compose down
sed -i 's/YOUR_APP_SERVER_IP/<app_server_ip>/' Jenkinsfile
git add Jenkinsfile && git commit -m "Set app server IP" && git push origin main
```
Port 8081 must be free, because the pipeline's Selenium stage uses it.
This push also triggers the first pipeline run, so finish Phases C and D first.

---

## Phase F - Run the pipeline (about 45 min, including fixes)

**Step F1 - Watch the first run**
Open the `todo-pipeline` job and click Build Now if it did not start by itself, then open Console Output.
It runs the stages in order: Sonar, Build, Trivy, Selenium, Push, Deploy. The first run is slow, because it downloads the scanner and Trivy database images.

**Step F2 - Check the results**
Take screenshots of the Stage View with all stages green, the SonarQube project dashboard, the Trivy report in the console, and the Selenium "3 passed" output.
Also check Docker Hub: both images should be there with the build number as the tag.

**Step F3 - Open the deployed app**
Open `http://<app_server_ip>:8081`.
This is the version Jenkins deployed to Kubernetes. Take a screenshot.

**Step F4 - Show that failing tests stop the pipeline**
In `tests/test_todo.py` change `"Todo App"` to `"Wrong Title"`, then commit and push.
The Selenium stage fails and Push and Deploy are skipped. Take a screenshot, then revert the change and push again.

---

## Phase G - Kubernetes demos (about 30 min)

Log in to the app server first: `ssh -i ~/mykey.pem ubuntu@<app_server_ip>`

**Step G1 - Show the running objects**
```
kubectl get all -n todo
kubectl get pvc -n todo
kubectl get configmap,secret -n todo
```
This lists the pods, services, deployments, the persistent volume claim, the ConfigMap and the Secret. Take a screenshot.

**Step G2 - Scaling**
```
kubectl scale deployment backend -n todo --replicas=4
kubectl get pods -n todo
```
Kubernetes starts two more backend pods straight away.
Take a screenshot, then scale back with `--replicas=2`.

**Step G3 - Self-healing**
```
kubectl get pods -n todo -l app=backend
kubectl delete pod <one-backend-pod-name> -n todo
kubectl get pods -n todo -l app=backend
```
After you delete a pod, Kubernetes starts a new one so the replica count stays the same. Take a screenshot.

**Step G4 - Data survives a database restart (persistent volume)**
```
kubectl delete pod -n todo -l app=postgres
kubectl get pods -n todo -w
```
Add an item in the app first, then delete the database pod. When the new pod is Running (press Ctrl+C), refresh the app and your item is still there.

**Step G5 - Rollout and rollback**
```
kubectl set image deployment/frontend frontend=nginx:1.27 -n todo
kubectl rollout history deployment/frontend -n todo
kubectl rollout undo deployment/frontend -n todo
```
This swaps the image, shows the history, and goes back to the previous version, as in your lab notes.
Run `kubectl rollout status deployment/frontend -n todo` after each change.

**Step G6 - Autoscaling (optional)**
```
kubectl get hpa -n todo
```
The HPA keeps the backend between 2 and 5 pods based on CPU. Take a screenshot.

---

## Phase H - Monitoring (about 30 min)

**Step H1 - Open Grafana**
Open `http://<app_server_ip>:3000` and log in with `admin` / `admin@123`.
Grafana runs in the `monitoring` namespace, separate from Jenkins and the pipeline.

**Step H2 - Import a dashboard**
Dashboards, New, Import, enter ID `17685` (the same dashboard as in your lab notes), choose Prometheus as the data source, then Import.
You can also import ID `315` or `15661` for cluster and pod CPU/memory. Take screenshots.

**Step H3 - Check Prometheus is scraping the backend**
Open `http://<app_server_ip>:9090`, go to Status, Targets, and find `serviceMonitor/monitoring/todo-backend`.
It should show UP. In Graph try `todo_http_requests_total` to see request counts. Take a screenshot.

**Step H4 - Fire an alert**
```
kubectl scale deployment backend -n todo --replicas=0
```
Wait about 2 minutes, then open Prometheus, Alerts. `TodoBackendDown` turns Pending, then Firing. Take a screenshot.
Bring the app back with `kubectl scale deployment backend -n todo --replicas=2`.

**Step H5 - Show monitoring survives a pipeline failure**
Make the pipeline fail again (Step F4) and open Grafana while it is failing.
It still works, because monitoring does not depend on Jenkins. Take a screenshot of both.

---

## Phase I - Final deliverables

- [ ] GitHub repo with all files, branches (main, dev, feature) and a merged pull request
- [ ] README (already in the repo)
- [ ] Architecture diagram (the Mermaid diagram in README.md renders on GitHub; screenshot it)
- [ ] Screenshots: running containers, Kubernetes pods, pipeline runs, Selenium results, SonarQube report, Trivy report, Grafana dashboards, Terraform apply, Ansible recap

## Cost control

Stop both EC2 instances when you are not working (Instance state, Stop). The Elastic IP keeps the same address, so nothing needs to change when you start them again. After starting, give the app server a few minutes, and the port-forward services restart on their own.
When the project is submitted, run `terraform destroy` in the `terraform` folder to remove everything it created.

## If something fails

| Problem | Fix |
|---|---|
| SonarQube container exits | Redo Step D1's `sysctl` lines, then `docker start sonarqube` |
| `permission denied` on docker in Jenkins | Redo Step A5 and make sure Jenkins restarted |
| Sonar stage fails on quality gate | Check the gate set in Step D3, or open the project issues list and fix them |
| Trivy fails on a CRITICAL | Update the base image tag in the Dockerfile and rebuild |
| Selenium cannot reach the app | Make sure nothing else uses port 8081, and run `docker ps` |
| Ansible cannot connect | Check the key path, the security group and that `-i` has a comma after the IP |
| Grafana/app page not loading | On the app server run `sudo systemctl status pf-grafana pf-app` |
| minikube out of memory | Use `t3.large` or bigger for the app server |
