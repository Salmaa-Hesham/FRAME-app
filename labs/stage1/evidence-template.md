# Stage 1 three-node lab results

Date:

## Node inventory

| Item | master | worker1 | worker2 |
| --- | --- | --- | --- |
| Ubuntu version | | | |
| Hostname | | | |
| vCPUs / RAM | | | |
| Host-only interface / MAC | | | |
| Host-only IPv4 / prefix | | | |
| NAT interface / IPv4 | | | |
| Default route / interface | | | |
| SSH username / tested command | | | |
| Clock synchronized? | | | |
| Unique machine-id and product UUID checked? | | | |
| IP retained after reboot? | | | |

## 1. Network and naming evidence

- One `ip route get` example for a peer VM and one for an internet destination:
- Why the two routes select different interfaces:
- A successful TCP connection from each node to another node:
- `getent hosts frame.stage1.test` result:
- `dig frame.stage1.test` result, the responding DNS server, and whether that server uses local `/etc/hosts` entries:
- How the chosen static addresses avoid the VirtualBox DHCP pool:
- Evidence that SSH and external package/DNS access still work:

## 2. HTTP, reverse proxy, and TLS evidence

- HTTP redirect status and Location header:
- Verified HTTPS request to the edge:
- Proxied catalog response showing `node: worker2`:
- CSR subject and signature verification result:
- Issued certificate issuer, subject, dates, and SAN:
- `openssl verify` result:
- Confirmation that the certificate public key matches worker1's private key (hashes only):
- Where each private key stayed throughout the lab:
- Why `curl --cacert` succeeds but ordinary curl does not trust the lab CA:
- Explain which hop is encrypted and which hop is plain HTTP:

## 3. Break/fix record

| Drill | Symptom / status | Commands and decisive evidence | Root cause | Fix | Verified recovered? |
| --- | --- | --- | --- | --- | --- |
| API process stopped | | | | | |
| Readiness marker absent | | | | | |
| API bound to loopback | | | | | |
| Certificate hostname mismatch | | | | | |
| Nonexistent route | | | | | |
| Port already occupied | | | | | |

## 4. FRAME architecture drawing

Insert your own diagram with Browser, frontend/Nginx, Django API, PostgreSQL, Redis, Celery worker, Celery Beat, migration job, and public sample media.

- Where Vue JavaScript executes:
- Trace sign-in and reading a saved list:
- Trace recording playback, queueing, and worker processing:
- Explain what Beat does if initial task publication fails:
- Explain why a migration Job is a release operation:
- Predict the result of database failure, worker failure, and frontend failure:
- Explain why three VMs do not mean exactly one app component per VM in Kubernetes:

## 5. Handoff to Kubernetes practice

- Stable host-only addresses and peer names documented:
- Unique node identity, SSH, DNS, route selection, and time checks complete:
- Proposed Kubernetes node IP / control-plane endpoint recorded:
- Runtime, CNI, Pod CIDR, Service CIDR, and firewall questions recorded for the Kubernetes stage:
- All temporary lab processes stopped and only lab-specific firewall rules removed:
- Baseline settings intentionally retained:

## Stage 1 completion decision

- Task 3: I can explain networking, HTTP/HTTPS, TLS, and reverse proxying using my lab evidence:
- Task 4: I can diagnose a connection problem using `curl`, `ss`, `ip`, and name-resolution tools:
- Task 5: I drew and can explain FRAME's full component/request flow:

Mark the original three roadmap items yourself after the corresponding evidence is complete. Do not paste private keys, passwords, or tokens into this report.
