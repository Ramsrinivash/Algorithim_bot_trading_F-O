# Cloud Server Setup Guide (Ubuntu LTS + Dedicated Static IPv4)

## Recommended Starting Profile
- OS: Ubuntu Server 24.04 LTS
- Network: Dedicated static public IPv4
- Compute: 4 vCPU, 8 GB RAM, SSD storage (size and benchmark under workload)
- Security: SSH key-only authentication, UFW firewall (`22`, `80`, `443` only), unattended security upgrades

## Preparation Steps
1. Provision Ubuntu LTS with a dedicated static IPv4.
2. Create a non-root deploy user with `sudo` and SSH key auth; disable root password login.
3. Configure UFW: `ufw allow 22/tcp`, `ufw allow 80/tcp`, `ufw allow 443/tcp`, `ufw enable`.
4. Install Docker Engine and Docker Compose v2.
5. Verify outbound static IP (`curl -s https://api.ipify.org`) and record it in `PUBLIC_STATIC_IP`.
6. Register the static IP with Angel One before any future LIVE pilot; keep `STATIC_IP_VERIFIED=false` until confirmed.
