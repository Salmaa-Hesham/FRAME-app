# DevOps learning checklist

Goal: prepare for international remote DevOps roles while operating FRAME, the Vue, Django, PostgreSQL, Redis, and Celery streaming application.

## How to track progress

For clickable checkboxes, open the [interactive roadmap](http://127.0.0.1:5174/roadmap.html) while the frontend preview is running. You can also open [roadmap.html](frontend/public/roadmap.html) directly in your browser; it works offline. Progress saves in the browser at the address you use. Use Export progress and Import progress to move your checklist between browsers, devices, or addresses.

Markdown previews display disabled checkboxes. To track progress in this file instead, change `- [ ]` to `- [x]` in the source, or copy the checklist into a GitHub issue. Browser progress is separate from this Markdown file and does not sync to GitHub. Commit Markdown progress updates with short notes about what you learned.

After editing the stages or tasks below, run `python scripts/sync_roadmap.py` from the repository root to update the browser version. Existing browser progress is preserved for unchanged task text within the same stage.

All boxes start unchecked because your completed courses and independent practice have not been confirmed. Existing application code, Dockerfiles, and starter CI are learning material; review and operate them yourself before marking the related tasks complete.

Work through the stages in order. Complete the course labs alongside the videos. Certification exams are optional. For courses that overlap, use the second course to fill gaps rather than repeating familiar lessons.

- **Deep:** perform normal tasks and troubleshoot common failures independently.
- **Working:** make routine changes with documentation and explain the result.
- **Familiar:** understand the purpose, terminology, and basic workflow.

**Start preparing the repository after Stage 3. Start the main infrastructure project after Stage 5. Stage 6 builds and publishes images using GitHub-hosted runners; Terraform comes in Stage 8.**

## Stage 1: Networking and application fundamentals

Target: strong fundamentals.

- [ ] Complete [DevOps Pre-Requisite Course](https://kodekloud.com/courses/devops-pre-requisite-course/), including its labs.
- [ ] Complete [12 Factor App](https://kodekloud.com/courses/12-factor-app/).
- [ ] Explain IP addresses, subnets, routing, ports, DNS, HTTP/HTTPS, TLS, and reverse proxies.
- [ ] Use `curl`, `ss`, `ip`, and `dig` or `nslookup` to investigate a connection problem in a Linux lab.
- [ ] Draw FRAME's request flow: browser, frontend, API, PostgreSQL; add Redis, worker, scheduler, and migration job and explain each role.

Ready to move on: you can distinguish an application error from a DNS, connectivity, or port problem.

## Stage 2: Linux administration

Target: deep.

- [ ] Complete [Linux Basics](https://kodekloud.com/courses/the-linux-basics-course/).
- [ ] Study the users, permissions, processes, services, networking, storage, and troubleshooting sections of [Linux Foundation Certified System Administrator](https://kodekloud.com/courses/linux-foundation-certified-system-administrator-lfcs).
- [ ] Use SSH keys to connect to a VirtualBox VM; practise users, groups, ownership, permissions, and `sudo`.
- [ ] Install a package, manage a service with `systemctl`, and investigate its logs with `journalctl`.
- [ ] Diagnose a stopped service, an occupied port, and disk usage in a disposable lab.
- [ ] Record each VM's actual OS, IP address, hostname, and SSH connection command in your lab notes.

Ready to move on: you can administer a Linux VM from the terminal and explain why a service failed to start.

## Stage 3: Git and GitHub

Target: deep Git; working GitHub.

- [ ] Complete [Git for Beginners](https://kodekloud.com/courses/git-for-beginners/).
- [ ] Study repository collaboration, pull requests, issues, and access controls in [GitHub Foundations](https://kodekloud.com/courses/github-foundation-certification).
- [ ] Practise branches, useful commits, pull requests, merge conflicts, and reverting a change.
- [ ] Create the FRAME GitHub repository with `streaming-platform/` as its repository root so `.github/workflows/` is at the top level.
- [ ] Check ignored files before the first push: keep `.env`, credentials, local databases, dependencies, and generated build output out of Git.
- [ ] Add the architecture diagram and use a pull request for a small documentation change.

Project checkpoint: your repository and collaboration workflow are ready. Begin keeping evidence of your work here.

## Stage 4: Bash and Python automation

Target: strong practical Bash; working Python.

- [ ] Complete [Shell Scripts for Beginners](https://kodekloud.com/courses/shell-scripts-for-beginners/).
- [ ] Complete [Python Basics](https://kodekloud.com/courses/python-basics).
- [ ] Practise arguments, environment variables, quoting, loops, functions, exit codes, and error handling.
- [ ] Write a script that checks FRAME's health endpoint and exits unsuccessfully when the service is unavailable.
- [ ] Write a small Python utility that reads JSON or application logs and prints a useful summary.
- [ ] Document how to run your scripts and demonstrate both success and failure cases.

Ready to move on: you can automate a repeatable task and make failures visible to whoever runs it.

## Stage 5: Docker — start the main infrastructure project

Target: deep.

- [ ] Complete [Docker Training Course for the Absolute Beginner](https://kodekloud.com/courses/docker-training-course-for-the-absolute-beginner).
- [ ] Explain images, containers, registries, layers, build context, ports, networks, volumes, and runtime configuration.
- [ ] Review and build FRAME's frontend and backend images; explain the build and runtime stages and what each image contains.
- [ ] Run API, worker, scheduler, and migration commands from the same backend image; explain why these roles share an image.
- [ ] Run the application with PostgreSQL and Redis on a Linux VM using container networking and persistent volumes. Compose is optional for this exercise.
- [ ] Verify sign-in, saved lists, playback progress, asynchronous worker processing, and persistence after containers are recreated.
- [ ] Practise logs, inspection, failed startup diagnosis, and image optimization; record image sizes before and after a meaningful change.

Project checkpoint: you can build and operate the containerized application manually. Continue implementing after every following stage.

## Stage 6: Continuous integration with GitHub Actions

Target: deep pipeline fundamentals and GitHub Actions; familiar Jenkins.

- [ ] Study [GitHub Actions Certification](https://kodekloud.com/courses/github-actions-certification/), focusing first on triggers, runners, jobs, steps, dependencies, caches, permissions, and secrets.
- [ ] Review FRAME's starter CI; run frontend checks and backend tests against a temporary PostgreSQL service in GitHub Actions.
- [ ] Build both Docker images on pull requests; publish images after successful checks on your chosen trusted branch or release event.
- [ ] Publish to GitHub Container Registry with commit-based tags and record the resulting image digests.
- [ ] Use minimal token permissions, pin third-party actions to reviewed commit SHAs, and prevent untrusted pull requests from publishing images or accessing deployment secrets.
- [ ] Deliberately break a test in a practice branch, inspect the failed workflow, fix it, and confirm publishing is blocked when checks fail.
- [ ] Manually pull a published version onto your VM and run it; demonstrate returning to a previous version.
- [ ] Study the controller/agent and pipeline basics in [Jenkins for Beginners](https://kodekloud.com/courses/jenkins-for-beginners) to recognise an alternative CI system.

Project checkpoint: a code change automatically produces tested, published images. GitHub supplies the build runner; you do not need Terraform, AWS infrastructure, or Kubernetes for this checkpoint. Automated deployment can come later.

## Stage 7: AWS fundamentals

Target: strong working knowledge of one cloud.

- [ ] Complete [Crash Course: AWS Basics](https://kodekloud.com/courses/crash-course-aws-basics).
- [ ] Study IAM, VPC, EC2, load balancing, S3, ECR, RDS, DNS, availability, and monitoring in [AWS Solutions Architect Associate](https://kodekloud.com/courses/aws-solutions-architect-associate-certification). Check your subscription access first.
- [ ] Explain public/private subnets, routes, security groups, IAM roles, and the difference between running PostgreSQL yourself and using RDS.
- [ ] Configure account MFA, restricted access, and billing alerts before creating resources; understand that alerts do not impose a hard spending cap.
- [ ] Deploy a small, manually configured FRAME cloud lab using your published images and draw its architecture.
- [ ] Document the resources, configuration, costs, and cleanup steps; remove resources that are no longer needed.

Project checkpoint: you understand the infrastructure you will automate. Keep VirtualBox as your regular local lab.

## Stage 8: Terraform

Target: deep.

- [ ] Complete [Terraform Basics Training Course](https://kodekloud.com/courses/terraform-basics-training-course).
- [ ] Use [Terraform Associate 004](https://kodekloud.com/courses/hashicorp-certified-terraform-associate-004) to fill gaps in state, backends, modules, imports, and change management.
- [ ] Codify the small AWS lab from Stage 7 using variables, outputs, provider version constraints, and reusable modules where useful.
- [ ] Configure protected remote state and locking; keep state and credentials out of the repository.
- [ ] Practise `fmt`, `validate`, `plan`, `apply`, import, drift detection, and controlled destruction in the lab.
- [ ] Recreate the lab from code and demonstrate that another plan has no unexpected changes.
- [ ] Add Terraform validation and plan review to CI, with a controlled apply process.

Project checkpoint: the cloud infrastructure is reproducible. Terraform manages infrastructure; your image build pipeline remains useful independently.

## Stage 9: Ansible

Target: strong working knowledge.

- [ ] Complete [Ansible Basics](https://kodekloud.com/courses/ansible-for-the-absolute-beginners-course).
- [ ] Practise inventory, SSH access, modules, variables, templates, handlers, and roles.
- [ ] Automate a common baseline across your VirtualBox VMs: required packages, users, time synchronization, and selected service settings.
- [ ] Keep secrets outside plaintext inventory and playbooks; practise Ansible Vault or an appropriate secret source.
- [ ] Run the playbook again and explain any changes; make routine configuration tasks idempotent.
- [ ] Rebuild a disposable VM's configuration using your playbooks and document the process.

Project checkpoint: Terraform creates cloud resources, while Ansible configures the Linux systems you manage. Managed services may reduce how much host configuration you need.

## Stage 10: Kubernetes

Target: progressively deep.

- [ ] Complete [Kubernetes for the Absolute Beginners](https://kodekloud.com/courses/kubernetes-for-the-absolute-beginners-hands-on-tutorial).
- [ ] Study and practise the workload, networking, storage, security, maintenance, and troubleshooting sections of [CKA](https://kodekloud.com/courses/cka-certification-course-certified-kubernetes-administrator/).
- [ ] Build a three-node VirtualBox cluster and explain the control plane, kubelet, container runtime, CNI, and cluster DNS.
- [ ] Deploy frontend, API, and worker Deployments; run migrations as a release Job and keep one active scheduler.
- [ ] Expose application workloads through Services and configure your chosen F5 NGINX Ingress Controller with hostname routing and TLS.
- [ ] Configure PostgreSQL and Redis persistence for the lab; understand the storage provisioner, backups, and recovery limitations.
- [ ] Add configuration, secret handling, probes, resource requests and limits, and appropriate workload identities/RBAC.
- [ ] Practise rolling updates, rollback, failed image pulls, unhealthy Pods, DNS failures, and a node drain; choose deployment strategies that fit each role.
- [ ] Verify a migration completes before the new application release and explain backward-compatible schema changes.

Project checkpoint: FRAME runs on Kubernetes using images built in Stage 6. API replicas share database-backed sessions; the scheduler has a strategy that avoids overlapping instances during normal updates.

Controller note: use the maintained F5 NGINX Ingress Controller selected for this project. The retired community `ingress-nginx` controller is a different project. See the [NGINX Kubernetes projects](https://kubernetes.nginx.org/).

## Stage 11: Helm

Target: working.

- [ ] Complete [Helm for Beginners](https://kodekloud.com/courses/helm-for-beginners/).
- [ ] Package FRAME's Kubernetes resources into a chart with documented values and sensible defaults.
- [ ] Separate environment configuration from templates and keep real secrets outside committed values files.
- [ ] Practise linting, rendering, installation, upgrades, release history, and rollback.
- [ ] Deploy the same chart into two namespaces with different values and document the migration process.

Project checkpoint: you can repeat application installations and review the resources a chart will create.

## Stage 12: Monitoring, alerting, and recovery

Target: deep practical monitoring; working Grafana and recovery operations.

- [ ] Study [Prometheus Certified Associate](https://kodekloud.com/courses/prometheus-certified-associate-pca/), including PromQL, Grafana, Alertmanager, and Kubernetes monitoring.
- [ ] Monitor cluster/node health, Pods, CPU, memory, restarts, and storage; add suitable application metrics or exporters for request rate, latency, errors, and worker processing.
- [ ] Build a Grafana dashboard and define one user-facing service objective with measurable indicators.
- [ ] Configure and deliberately trigger alerts for unavailability and elevated errors; write the response steps.
- [ ] Use FRAME's request IDs and logs to investigate a failed request; learn the distinction between metrics, logs, and traces.
- [ ] Create a PostgreSQL backup and restore it into a separate test database; verify application data after restoration.
- [ ] Run a controlled failure exercise and record what happened, how you detected it, and how you recovered.

Project checkpoint: you can detect a problem, investigate it, and demonstrate recovery. A persistent volume alone is not a backup.

## Stage 13: GitOps with Argo CD

Target: working.

- [ ] Complete [GitOps with ArgoCD](https://kodekloud.com/courses/argocd/).
- [ ] Store the chart or deployment configuration in Git and connect Argo CD to the repository and target cluster.
- [ ] Keep CI responsible for testing/building/publishing images; use a reviewed configuration change to select the image version Argo CD deploys.
- [ ] Practise sync, health inspection, drift detection, and controlled promotion between environments.
- [ ] Recover a failed release by reverting the desired configuration in Git and verifying Argo CD reconciles it.
- [ ] Document repository access, cluster permissions, secret handling, and the migration release process.

Project checkpoint: Git records the desired application version and Argo CD reconciles the cluster to it.

## Stage 14: DevSecOps and portfolio evidence

Target: working security practices and clear operational communication.

Security starts in Stage 1; this stage brings the controls together after you understand the platform.

- [ ] Study the relevant CI, container, and Kubernetes security sections of [DevSecOps](https://kodekloud.com/courses/devsecops/).
- [ ] Add dependency, image vulnerability, and secret scanning; document how findings are reviewed and fixed.
- [ ] Review non-root containers, capabilities, image provenance, RBAC, network policies, and secret rotation; verify your CNI enforces any network policies you rely on.
- [ ] Perform a controlled deployment and recovery demonstration, including database recovery and returning to a previous application version.
- [ ] Write an English README with architecture diagrams, setup instructions, release steps, troubleshooting notes, and one incident report.
- [ ] Document measured limits, costs, security decisions, and improvements you would make for a production deployment.
- [ ] Record a short demo and use the project to explain a real problem, your investigation, the change, and the evidence that it worked.

Project checkpoint: you have a reproducible platform and can explain how you build, deploy, observe, secure, and recover it. Describe its measured capabilities honestly; it remains a learning platform rather than evidence of Netflix-scale operations.

## Keep for later

These topics are optional follow-ups once the main workflow is comfortable:

- Istio and service-mesh internals.
- Go development and Kubernetes operators.
- A second cloud provider.
- Advanced Jenkins, GitLab CI, or Azure DevOps specialization.
- Advanced certification preparation beyond the practical sections used above.

## Course access and references

This checklist carries forward the agreed roadmap for international remote roles; it is not a statistical ranking of tools. Course links point to KodeKloud. Its [course catalog](https://kodekloud.com/courses) and [plan comparison](https://support.kodekloud.com/difference-between-kodekloud-plans) explain availability. The AWS Solutions Architect Associate course and cloud playgrounds are listed as Pro features; confirm access before scheduling them. You can continue Linux, containers, and Kubernetes practice in VirtualBox.

For Stage 6, see GitHub's [hosted runners](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) and [publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images) guides. For Stage 8, see [Terraform's role](https://developer.hashicorp.com/terraform/intro).
