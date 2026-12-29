# Stage 1 lab: prepare three Ubuntu nodes and trace a secure request

This guided lab completes the three remaining practical items in Stage 1. You will configure useful foundations on `master`, `worker1`, and `worker2`, troubleshoot a small HTTP service, issue a TLS certificate, and draw FRAME's architecture.

You confirmed that all three machines run Ubuntu 24 server and Kubernetes has not been installed. Start by recording the exact Ubuntu release inside each guest. VirtualBox's guest-type labels are not authoritative; the stored labels currently differ from your actual installations.

Allow several sessions. Finish each checkpoint before moving on. This creates no Dockerfiles or Kubernetes manifests, installs no Kubernetes components, and makes no changes to your VMs automatically.

## The lab and your future cluster

| VM | Temporary lab role | Future cluster role |
| --- | --- | --- |
| `master` | HTTP client and private training CA | Control-plane node |
| `worker1` | Nginx static page and HTTPS reverse proxy | Worker node |
| `worker2` | Small Python training API | Worker node |

```mermaid
flowchart LR
    M["master: curl client"] -->|"HTTPS :18443"| W1["worker1: Nginx"]
    W1 -->|"HTTP :18081, preserve /api/..."| W2["worker2: Python training API"]
    CA["Training CA on master"] -.->|"Signs worker1 certificate beforehand"| W1
    W1 --> Static["Static training page"]
```

The API supplied here is a small teaching substitute, not FRAME's Django backend. It lets you focus on networking before the application/container stages. These temporary host processes do not determine where Kubernetes will later schedule FRAME components.

**Keep afterward:** stable host-only addresses, correct hostnames and peer-name resolution, SSH access, working internet/DNS, synchronized clocks, and your evidence report.

**Stop/remove afterward:** temporary API and Nginx processes and only the firewall exceptions created for this lab. Keep training credentials out of Kubernetes's PKI.

Copy [evidence-template.md](evidence-template.md) to your own results file. It tells you exactly which observations and explanations to record. Check the original three roadmap items only when their evidence is complete; this lab does not change your saved progress.

## Session 1 — inventory, persistent addressing, and basic node preparation

### 1. Start the VMs and discover their current addresses

Use each VM's VirtualBox console first. Run these commands **inside each Ubuntu VM**, not in Windows or WSL:

```bash
cat /etc/os-release
hostnamectl
ip -br -4 address
ip -br link
ip route
free -h
nproc
timedatectl status
cat /etc/machine-id
sudo cat /sys/class/dmi/id/product_uuid
```

Record the results for all three nodes. Hostname, machine identity, NIC MAC addresses, and product UUID should not be identical across cloned nodes. If you find duplicates, resolve that node-cloning issue before treating the machines as distinct Kubernetes nodes; do not regenerate identities blindly.

Your VirtualBox configuration was inspected read-only:

- Each VM has **2 vCPUs and 4 GB RAM**.
- Adapter 1 is on `VirtualBox Host-Only Ethernet Adapter`.
- Adapter 2 uses ordinary NAT.
- The Windows host-only adapter is `192.168.56.1/24`.
- The VirtualBox DHCP server is `.100`, with an enabled allocation pool `.101–.254`.

The host-only interface connects the host and peer VMs. NAT provides outbound internet access. Determine which Linux interface corresponds to each adapter by its address/MAC and VirtualBox settings; do not assume interface names. Ordinary per-VM NAT addresses can repeat on separate VMs and must not be your cluster's peer addresses.

### 2. Plan stable host-only addresses

Proposed addresses, **after checking for conflicts**:

| Node | Host-only IPv4/prefix |
| --- | --- |
| master | `192.168.56.10/24` |
| worker1 | `192.168.56.11/24` |
| worker2 | `192.168.56.12/24` |

These are outside the observed DHCP pool, but that alone does not prove they are unused. Check other VMs/static assignments, the current inventory, and neighbor information. An unanswered ping alone is not proof an address is free. If these addresses are already correctly configured, retain them rather than changing them again.

Install the basic lab tools on **all three VMs**, using the existing working NAT connection:

```bash
sudo apt-get update
sudo apt-get install -y curl dnsutils iproute2 iputils-ping iputils-arping netcat-openbsd openssl python3 openssh-server
```

Before assigning a proposed address, use duplicate-address detection on the host-only interface. For example, replace the interface and candidate below with your observed values:

```bash
read -r -p 'Host-only Linux interface: ' LAB_IF
read -r -p 'Proposed, not-yet-assigned host-only IP for this node: ' LAB_CANDIDATE
sudo arping -D -I "$LAB_IF" -c 3 "$LAB_CANDIDATE"
```

Replies indicating another owner mean you need another address. Combine this with your inventory; do not overwrite an existing assignment just because a scan misses a powered-off guest.

### 3. Persist each approved address with Netplan

Perform this step from the **VirtualBox console** because an IP change interrupts an SSH connection. Keep the NAT configuration and internet default route intact.

```bash
sudo netplan get
ls /etc/netplan
```

Identify the existing configuration file and its logical ID for the host-only NIC. Netplan IDs can use `match`/`set-name`; they need not equal the Linux interface name. Back up the file you will edit:

```bash
read -r -p 'Existing Netplan YAML file, full path under /etc/netplan/: ' LAB_NETPLAN_FILE
sudo cp -a -- "$LAB_NETPLAN_FILE" "${LAB_NETPLAN_FILE}.frame-stage1.bak"
sudoedit "$LAB_NETPLAN_FILE"
```

Edit the **existing host-only NIC stanza** so `dhcp4` is false and `addresses` contains that node's approved address with `/24`. Retain other relevant settings and the existing renderer. Leave the NAT NIC on its working DHCP configuration. Do not paste a replacement configuration over both NICs, and do not add a default gateway through the host-only adapter.

For example, the host-only stanza's relevant values on master would be `dhcp4: false` and `addresses: [192.168.56.10/24]`. Worker addresses differ as shown above. If a file is explicitly generated by cloud-init, identify how that guest manages persistent network configuration before editing; do not assume a generated file will survive subsequent provisioning.

```bash
sudo netplan generate
sudo netplan try --timeout 120
```

During the trial, use another terminal/console to check the new address and unchanged default route. Confirm only when peer/host access and outbound connectivity work. If it fails, let the trial revert, then inspect the actual running and on-disk configuration. Restore your backed-up file from the console if needed, generate/apply the restored configuration, and verify before rebooting.

After accepting a working configuration, reboot **one VM at a time** and confirm its address persists. No Kubernetes installation should be attempted to fix a network baseline that is still unreliable.

### 4. Define lab variables and peer names

From here onward, examples use the proposed addresses. If you approved different addresses, change the following values everywhere. Run this block in each working VM shell and in your WSL administration shell:

```bash
export LAB_MASTER_IP=192.168.56.10
export LAB_WORKER1_IP=192.168.56.11
export LAB_WORKER2_IP=192.168.56.12
export LAB_DIR="$HOME/frame-stage1"
mkdir -p "$LAB_DIR" "$LAB_DIR/pki" "$LAB_DIR/logs" "$LAB_DIR/www"
```

The variables are shell-local; repeat the block in new shells. In your VM terminals, `$HOME` refers to that VM's user home, not your WSL home.

On **all three VMs**, back up `/etc/hosts`, then use `sudoedit /etc/hosts` to give each approved peer address these aliases:

```text
192.168.56.10 master master.k8s.test
192.168.56.11 worker1 worker1.k8s.test frame.stage1.test
192.168.56.12 worker2 worker2.k8s.test
```

Keep the normal IPv4/IPv6 localhost entries and unrelated entries. Ensure each node's short name resolves to its host-only address rather than a duplicate `127.0.1.1` hostname alias. Replace or adjust only conflicting aliases for these three nodes.

```bash
getent ahostsv4 master
getent ahostsv4 worker1
getent ahostsv4 worker2
getent ahostsv4 frame.stage1.test
dig +short example.com
dig frame.stage1.test
```

`getent` uses the system name-service configuration, including `/etc/hosts`. `dig` itself sends a DNS query rather than reading that file. However, Ubuntu's local DNS stub at `127.0.0.53` is provided by systemd-resolved, which normally reads `/etc/hosts` too. Consequently, `dig frame.stage1.test` can succeed through that stub after you configure the local alias, even though no external DNS zone exists. A resolver without that local mapping may instead return NXDOMAIN. Inspect the `SERVER` line and local mappings before interpreting the result; do not replace your DNS servers to force either outcome. See [systemd-resolved's hosts-file behavior](https://www.freedesktop.org/software/systemd/man/latest/resolved.conf.html#ReadEtcHosts=).

Every node must resolve all three peer names and the lab alias to the approved host-only addresses. To identify missing mappings unambiguously, label the individual lookups:

```bash
for LAB_NAME in master worker1 worker2 frame.stage1.test; do
  printf '%s: ' "$LAB_NAME"
  getent ahostsv4 "$LAB_NAME" || printf 'NOT RESOLVED\n'
done
```

The STREAM, DGRAM, and RAW rows refer to socket types, not three different IP addresses. A `getent` result is a name-to-address mapping; verify actual NIC assignments separately with `ip -br -4 address`. Inconsistent or stale hosts-file entries can otherwise look like network-address problems.

### 5. Verify routes, SSH, time, and peer connectivity

On each node:

```bash
ip route get "$LAB_MASTER_IP"
ip route get "$LAB_WORKER1_IP"
ip route get "$LAB_WORKER2_IP"
ip route get 1.1.1.1
curl -I --connect-timeout 3 --max-time 10 https://example.com
sudo systemctl enable --now ssh
ss -lnt
timedatectl status
```

A route to another VM should use the host-only interface. The internet route should use NAT. A route to the node itself is local. If clocks are not synchronized, investigate the configured time service; on a normal Ubuntu installation `sudo timedatectl set-ntp true` enables the available network-time implementation, after which you must verify synchronization actually succeeds.

Check `sudo ufw status verbose`. If UFW is already active and SSH is not allowed from the host-only network, add a persistent administration rule on each VM. Set that VM's actual interface and approved IPv4 address first:

```bash
read -r -p 'This VM host-only interface: ' LAB_IF
read -r -p 'This VM approved host-only IPv4 address, without /24: ' LAB_NODE_IP
# Apply only when UFW is already active and this allowance is needed:
sudo ufw allow in on "$LAB_IF" proto tcp from 192.168.56.0/24 to "$LAB_NODE_IP" port 22 comment 'frame-node-admin-ssh'
```

The source subnet above matches your observed host-only network; update it if your approved network differs. Retain this intentional administration rule during cleanup. It is distinct from the temporary `frame-stage1-*` application rules. Do not enable an inactive firewall as a side effect of this exercise.

From each VM, test at least one other node's SSH listener with `nc -vz -w 3 PEER_IP 22`, substituting an address from your table. Complete a six-direction peer matrix if you want stronger evidence. A port's TCP connection succeeding does not prove SSH authentication will succeed.

For SSH administration from WSL, use an existing suitable administration key or create a dedicated new key without overwriting an existing file. Set your actual Ubuntu username; if usernames differ, use the right user for each target:

```bash
read -r -p 'Ubuntu login username: ' LAB_SSH_USER
export LAB_SSH_USER
export LAB_SSH_KEY="$HOME/.ssh/frame-stage1"
# Only if this new key path does not already exist:
ssh-keygen -t ed25519 -f "$LAB_SSH_KEY" -C frame-stage1-lab
ssh-copy-id -i "$LAB_SSH_KEY.pub" "$LAB_SSH_USER@$LAB_MASTER_IP"
ssh-copy-id -i "$LAB_SSH_KEY.pub" "$LAB_SSH_USER@$LAB_WORKER1_IP"
ssh-copy-id -i "$LAB_SSH_KEY.pub" "$LAB_SSH_USER@$LAB_WORKER2_IP"
ssh -i "$LAB_SSH_KEY" "$LAB_SSH_USER@$LAB_MASTER_IP" hostname
```

Before accepting a first SSH host key, compare its fingerprint with the matching public host key shown in that VM's console, for example `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` for an Ed25519 host key. Keep your administration private key in WSL; do not copy it among the VMs. If SSH is unavailable, use the console to establish the SSH service/firewall baseline rather than disabling security controls.

**Checkpoint:** all nodes retain their approved IPs after reboot; peers resolve correctly; routing, external DNS, SSH, and time checks work. Record results before adding application listeners.

## Session 2 — run an API and distinguish network failures from HTTP failures

### 6. Copy the public lab files

In **WSL**, change to the project directory. These commands transfer only the helper and public configuration templates. They do not copy your application's `.env`, database, or any private key:

```bash
cd /mnt/c/Users/hesham.s/Documents/GigglesWasHere/streaming-platform
scp -i "$LAB_SSH_KEY" labs/stage1/server.py "$LAB_SSH_USER@$LAB_WORKER2_IP:frame-stage1/"
scp -i "$LAB_SSH_KEY" labs/stage1/nginx.conf.template "$LAB_SSH_USER@$LAB_WORKER1_IP:frame-stage1/"
scp -i "$LAB_SSH_KEY" labs/stage1/server-extensions.cnf "$LAB_SSH_USER@$LAB_MASTER_IP:frame-stage1/"
```

### 7. Account for an active UFW firewall

Run `sudo ufw status verbose` on each VM and record the starting state. If inactive, do not enable it just for this lab. If active, add only the lab traffic below on the identified host-only interface. Keep SSH access allowed; do not turn off UFW or flush nftables to make a test pass.

On **worker1**, set `LAB_IF` to its host-only interface, then allow master to reach the training proxy:

```bash
sudo ufw allow in on "$LAB_IF" proto tcp from "$LAB_MASTER_IP" to "$LAB_WORKER1_IP" port 18080 comment 'frame-stage1-http'
sudo ufw allow in on "$LAB_IF" proto tcp from "$LAB_MASTER_IP" to "$LAB_WORKER1_IP" port 18443 comment 'frame-stage1-https'
```

On **worker2**, set its own host-only `LAB_IF`; allow the edge and the diagnostic client to reach the API:

```bash
sudo ufw allow in on "$LAB_IF" proto tcp from "$LAB_WORKER1_IP" to "$LAB_WORKER2_IP" port 18081 comment 'frame-stage1-edge-api'
sudo ufw allow in on "$LAB_IF" proto tcp from "$LAB_MASTER_IP" to "$LAB_WORKER2_IP" port 18081 comment 'frame-stage1-client-api'
```

Custom firewall rules outside UFW may still apply. Inspect those rules if necessary; do not replace them with a blanket allow rule.

### 8. Start and inspect the API

On **worker2**, check that port 18081 is unused, create the readiness marker, and start the service in the foreground:

```bash
ss -lntp
touch "$LAB_DIR/ready"
python3 "$LAB_DIR/server.py" --bind "$LAB_WORKER2_IP" --port 18081 --ready-file "$LAB_DIR/ready" --node-name worker2
```

Leave that terminal open. Use a second worker2 terminal for inspection. The helper uses only Python's standard library: no virtual environment or pip installation is necessary for this particular program.

On **master**, predict each result, then run:

```bash
nc -vz -w 3 "$LAB_WORKER2_IP" 18081
curl --connect-timeout 3 --max-time 5 -i "http://$LAB_WORKER2_IP:18081/healthz/"
curl --connect-timeout 3 --max-time 5 -i http://worker2:18081/api/v1/catalog/
curl --connect-timeout 3 --max-time 5 -i http://worker2:18081/no-such-route
```

Expected results: TCP succeeds; health and catalog return 200 with `node: worker2`; the unknown route returns 404. Compare access by IP and by name. Explain why a 404 establishes that an HTTP server answered, whereas connection refusal does not.

On worker2, use `ss -lntp` and the helper's request logs to identify the listening process, address, port, and the peer's source IP. For this bound listener, use its host-only IP even when testing locally; `127.0.0.1:18081` is a different listening address.

## Session 3 — issue a certificate and configure the HTTPS reverse proxy

### 9. Create the private training CA on master

On **master**, generate a fresh short-lived CA. Use a passphrase when OpenSSL prompts for the CA private key. Run this only when these lab filenames do not already exist; inspect/reuse an existing intended lab setup instead of overwriting credentials.

```bash
umask 077
openssl req -x509 -newkey rsa:3072 -sha256 -days 7 \
  -keyout "$LAB_DIR/pki/lab-ca.key" -out "$LAB_DIR/pki/lab-ca.crt" \
  -subj '/CN=FRAME Stage1 Training CA' \
  -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign'
```

The private CA key stays on master. Its root certificate is public. This private CA is trusted only where you explicitly choose it; do not install it into system/browser trust stores for this exercise.

### 10. Generate worker1's private key and CSR on worker1

On **worker1**, use fresh lab filenames. If `server.key` or `server.csr` already exists, inspect the existing setup rather than overwriting a key that may already have an issued certificate:

```bash
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$LAB_DIR/pki/server.key"
openssl req -new -key "$LAB_DIR/pki/server.key" -out "$LAB_DIR/pki/server.csr" \
  -subj '/CN=frame.stage1.test' -addext 'subjectAltName=DNS:frame.stage1.test'
openssl req -in "$LAB_DIR/pki/server.csr" -noout -verify -subject
```

The unencrypted server key is protected by the user-only file permissions established by `umask 077`; the unprivileged lab Nginx process needs to read it. The CSR contains the public key and requested identity, not that private key. A valid CSR signature proves key possession, not domain ownership or browser trust.

In **WSL**, relay only the CSR from worker1 to master using your administration key:

```bash
scp -3 -i "$LAB_SSH_KEY" "$LAB_SSH_USER@$LAB_WORKER1_IP:frame-stage1/pki/server.csr" "$LAB_SSH_USER@$LAB_MASTER_IP:frame-stage1/pki/"
```

### 11. Validate and sign the request on master

On **master**, inspect the request. Confirm its subject, public key, signature verification, and requested SAN. As the administrator of this private lab, verify that your name-to-IP plan actually assigns the requested name to worker1. You are manually approving lab identity here, not implementing a public CA's ACME domain-validation service.

```bash
openssl req -in "$LAB_DIR/pki/server.csr" -noout -verify -text
cat "$LAB_DIR/server-extensions.cnf"
openssl x509 -req -in "$LAB_DIR/pki/server.csr" \
  -CA "$LAB_DIR/pki/lab-ca.crt" -CAkey "$LAB_DIR/pki/lab-ca.key" -CAcreateserial \
  -out "$LAB_DIR/pki/server.crt" -days 3 -sha256 -extfile "$LAB_DIR/server-extensions.cnf"
openssl verify -CAfile "$LAB_DIR/pki/lab-ca.crt" -verify_hostname frame.stage1.test "$LAB_DIR/pki/server.crt"
openssl x509 -in "$LAB_DIR/pki/server.crt" -noout -subject -issuer -dates -ext subjectAltName
```

The extensions file states the name the CA approves and marks this as a server certificate, not another CA. OpenSSL requests your CA-key passphrase when signing. Explain why the CSR and issued certificate contain the same server public key, but have different roles and signatures.

In **WSL**, relay only the issued certificate back to worker1:

```bash
scp -3 -i "$LAB_SSH_KEY" "$LAB_SSH_USER@$LAB_MASTER_IP:frame-stage1/pki/server.crt" "$LAB_SSH_USER@$LAB_WORKER1_IP:frame-stage1/pki/"
```

On **worker1**, these public-key hashes should match:

```bash
openssl pkey -in "$LAB_DIR/pki/server.key" -pubout | openssl sha256
openssl x509 -in "$LAB_DIR/pki/server.crt" -pubkey -noout | openssl sha256
```

At this point master has the CA private key; worker1 has the server private key. Neither private key was transferred. Public certificates and the CSR were the only PKI files copied.

### 12. Run a separate, unprivileged Nginx instance on worker1

If `nginx` is not installed, install it on **worker1**. On a fresh node, Ubuntu's package may automatically start the default system service. If this install created that service for the lab, stop/disable that newly installed default instance so it does not keep port 80 occupied for later work:

```bash
sudo apt-get install -y nginx
# Only for a newly installed default instance created for this lab:
sudo systemctl disable --now nginx
```

If Nginx already existed, inspect and leave its service/configuration alone. The lab uses a separate configuration and high ports. Do not edit `/etc/nginx/nginx.conf` or replace another website.

On worker1, confirm ports 18080 and 18443 are unused, then render and inspect the supplied template:

```bash
ss -lntp
mkdir -p "$LAB_DIR/tmp/client" "$LAB_DIR/tmp/proxy" "$LAB_DIR/tmp/fastcgi" "$LAB_DIR/tmp/uwsgi" "$LAB_DIR/tmp/scgi"
printf '%s\n' '<!doctype html><html lang="en"><title>FRAME Stage 1</title><h1>Training edge on worker1</h1></html>' > "$LAB_DIR/www/index.html"
sed -e "s/__EDGE_IP__/$LAB_WORKER1_IP/g" -e "s/__API_IP__/$LAB_WORKER2_IP/g" \
  "$LAB_DIR/nginx.conf.template" > "$LAB_DIR/nginx.conf"
cat "$LAB_DIR/nginx.conf"
nginx -t -p "$LAB_DIR/" -c "$LAB_DIR/nginx.conf"
nginx -p "$LAB_DIR/" -c "$LAB_DIR/nginx.conf" -g 'daemon off;'
```

Run this Nginx command **without sudo** and keep it in the foreground. All its files are under your dedicated lab directory. The configuration serves a local page and edge-only `/healthz/`, redirects HTTP 18080 to HTTPS 18443, and proxies `/api/...` to worker2:18081.

Notice that `proxy_pass` has no URI suffix: the upstream still receives `/api/v1/catalog/`. It must not silently become `/v1/catalog/`.

### 13. Verify HTTP, trust, TLS, and forwarding from master

On **master**, predict each outcome first:

```bash
curl --connect-timeout 3 --max-time 5 -I http://frame.stage1.test:18080/
curl --connect-timeout 3 --max-time 5 -i https://frame.stage1.test:18443/
curl --connect-timeout 3 --max-time 5 --cacert "$LAB_DIR/pki/lab-ca.crt" -i https://frame.stage1.test:18443/
curl --connect-timeout 3 --max-time 5 --cacert "$LAB_DIR/pki/lab-ca.crt" -i https://frame.stage1.test:18443/healthz/
curl --connect-timeout 3 --max-time 5 --cacert "$LAB_DIR/pki/lab-ca.crt" -i https://frame.stage1.test:18443/api/v1/catalog/
```

Expected: 308 redirect, untrusted-CA verification failure, then verified 200 responses. The static page comes from worker1; the proxied catalog identifies worker2. Do not use `curl -k` to turn a failed verification into an apparent success.

Now bypass ordinary name resolution explicitly, while still validating the intended certificate name:

```bash
curl --resolve "frame.stage1.test:18443:$LAB_WORKER1_IP" \
  --cacert "$LAB_DIR/pki/lab-ca.crt" --connect-timeout 3 --max-time 5 \
  -i https://frame.stage1.test:18443/api/v1/catalog/
```

This separates a name-resolution problem from TLS/HTTP problems. In a second worker1 terminal, inspect `tail -n 20 "$LAB_DIR/logs/access.log"` and `tail -n 20 "$LAB_DIR/logs/error.log"`; compare the API's logs on worker2.

**Checkpoint:** the client validates a CA-signed server certificate with a matching SAN, receives the static page from worker1, and receives the API response from worker2 through the proxy. HTTPS protects master→worker1. The worker1→worker2 hop is plain HTTP in this lab, so this is not encryption of every hop.

## Session 4 — break/fix and the FRAME architecture

### 14. Diagnose controlled failures

Change one thing at a time. Before restoring it, capture a symptom, one decisive command/log entry, and the cause in your evidence report. Restore and verify each drill before the next one. Stop only your foreground lab processes, never kubelet/containerd or an unrelated server.

| Drill | Introduce the fault | Required investigation and recovery |
| --- | --- | --- |
| API stopped | Ctrl+C in worker2's API terminal. | Compare edge `/healthz/` with `/api/healthz/`; inspect `ss`, direct curl, and Nginx errors. A refused upstream normally produces 502; a dropped/timed-out upstream can produce 504. Restart the original API command and verify. |
| Unready application | On worker2, move `ready` to `ready.off` inside the lab directory. | Compare `/api/healthz/` (200) with `/api/readyz/` (503). Process alive and ready for traffic are different observations. Move the marker back. |
| Wrong bind address | Stop the API, then restart with `--bind 127.0.0.1` instead of worker2's host-only IP. | Local loopback curl on worker2 succeeds; peer access fails. Use `ss -lntp` and `ip address` to explain why. Restore the host-only binding. |
| Wrong TLS hostname | On master, use `--resolve wrong.stage1.test:18443:WORKER1_IP` with URL `https://wrong.stage1.test:18443/`, the real CA file, and your actual worker1 IP. | The chain can be trusted while hostname validation fails. Explain the SAN mismatch; restore the correct name. Do not bypass verification. |
| Wrong URL | Request `/no-such-route` over verified HTTPS. | Explain why 404 means an HTTP response arrived. Compare it with connection refusal. Return to a valid route. |
| Port collision | In another worker2 terminal, try starting a second API on the same host-only IP and port. | The second process fails to bind while the first continues. Identify the owner with `ss`; leave the original running. |

For the readiness drill, the exact marker moves on worker2 are:

```bash
mv "$LAB_DIR/ready" "$LAB_DIR/ready.off"
# Inspect the two health/readiness endpoints from master, then restore:
mv "$LAB_DIR/ready.off" "$LAB_DIR/ready"
```

Ordinary `curl -i` can exit successfully after receiving an HTTP 404/503. `curl -f` additionally treats many HTTP error statuses as failure. Record the HTTP status as well as whether the TCP/TLS connection succeeded.

### 15. Draw the real FRAME flow yourself

Before opening [the reference architecture](../../docs/ARCHITECTURE.md), draw FRAME using these labels: Browser, Vue/static frontend, Nginx, Django API, PostgreSQL, Redis, Celery worker, Celery Beat, migration job, and public sample media.

Add arrows that explain:

1. Where Vue's JavaScript executes, which process serves its files, and where API requests go.
2. Sign-in and reading a user's saved list, including where sessions and saved entries persist.
3. Playback bytes versus playback metadata and progress. The supplied sample video is a public static asset; it does not flow through PostgreSQL or Celery.
4. A playback event being committed to PostgreSQL, queued through Redis, and processed by a worker that updates PostgreSQL.
5. Beat periodically finding pending events so missed task publication can be retried.
6. A release migration job changing database schema before compatible application processes use it. It is not an always-running request handler.

Annotate the behavior if the frontend, database, worker, or Redis stops. Distinguish synchronous request handling from queued work. Then compare against the reference and revise your drawing in your own words.

Your temporary lab has no PostgreSQL, Redis, or Celery deployment. Those arrows belong to your explanation of the real project, not services you should pretend were exercised here.

## Cleanup and handoff to Kubernetes

1. Stop the dedicated foreground Nginx on worker1 and API on worker2 with Ctrl+C. Verify the three temporary ports no longer listen using `ss -lntp`.
2. If you created UFW rules, run `sudo ufw status numbered` and remove only entries labelled `frame-stage1-*`. Re-list after each deletion because rule numbers shift. Preserve the pre-existing firewall state and SSH access.
3. Retain the host-only addresses, working NAT configuration, peer-name mappings, SSH access, tools, and synchronized time. The `frame.stage1.test` alias can be removed later or retained explicitly as a lab-only name.
4. Keep private keys in the VM lab directories. Do not commit or paste them. Do not use this short-lived CA or leaf certificate for Kubernetes's control-plane PKI.
5. Leave any pre-existing Nginx service unchanged. If Nginx was installed solely for this exercise, leave its default system service disabled so port 80 is not unexpectedly occupied later.

Record these observations for the Kubernetes stage:

```bash
swapon --show
sysctl net.ipv4.ip_forward
ip route
ss -lnt
```

These are observations, not instructions to disable swap or change forwarding now. Runtime, kubelet, CNI, swap policy, forwarding, and firewall configuration will be chosen together in the Kubernetes stage.

Your two-NIC layout makes **node address selection** important: record the host-only addresses intended for kubelet node IPs, the control-plane advertise address, and later CNI interface/address selection. Do not let unrelated per-VM NAT addresses become the node-to-node addresses.

For your later port plan, the API server normally uses TCP 6443; kubelet uses TCP 10250. etcd 2379–2380 is restricted to the control-plane/etcd participants. Scheduler/controller-manager listeners are normally local control-plane concerns. NodePort ranges and CNI-specific ports are opened only as required by the chosen design. A closed 6443 now is expected because no API server has been installed; `nc` failure alone cannot distinguish an absent listener from every possible firewall condition.

**Pass criteria for the original three tasks:**

| Roadmap item | Evidence needed before you check it |
| --- | --- |
| Explain networking, HTTP/HTTPS, TLS, and reverse proxies | Explain your two NICs and routes, NSS versus DNS, CA/CSR/certificate/private-key roles, and both proxy hops using actual results. |
| Troubleshoot with `curl`, `ss`, `ip`, and name-resolution tools | Complete the break/fix report with observations, root causes, and verified recovery. |
| Draw FRAME's request flow and component roles | Produce your own correct diagram and trace both synchronous requests and queued processing, including migrations and Beat. |

## References

The exercises and helper code are original training material. Protocol and tool references:

- [VirtualBox networking modes](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html) explains the separation of host-only and NAT networking.
- [Netplan configuration](https://netplan.readthedocs.io/en/stable/netplan-yaml/) and [trial application](https://netplan.readthedocs.io/en/stable/netplan-try/) document persistent network settings and testing changes.
- [Kubeadm prerequisites](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/) covers unique node identity, network adapters, connectivity, and installation prerequisites.
- [Kubernetes ports](https://kubernetes.io/docs/reference/networking/ports-and-protocols/) is the reference for the later cluster firewall plan.
- [Nginx beginner guide](https://nginx.org/en/docs/beginners_guide.html) and [proxy_pass](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass) explain standalone configuration, static files, and proxy behavior.
- [OpenSSL requests](https://docs.openssl.org/3.0/man1/openssl-req/) and [certificates](https://docs.openssl.org/3.0/man1/openssl-x509/) document the CSR and certificate operations used here.
- [curl manual](https://curl.se/docs/manpage.html) documents certificate verification, `--cacert`, `--resolve`, and HTTP error handling.
