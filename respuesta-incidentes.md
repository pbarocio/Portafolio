# Incident Response: Critical Vulnerability in MikroTik Routers

[Versión en español](respuesta-incidentes-es.md)

An operations note, not a code project: how I responded to the disclosure of a critical authentication vulnerability in RouterOS (known as MikroTrick) across the fleet I administer: 5 branch routers and 1 lab router, all managed only over a private network, with no services exposed to the internet.

## What I did

1. **Verified exposure before patching blindly.** I confirmed no router had management exposed to the internet: access is only over private VPN and local network. That lowered the immediate risk, but did not remove the task.
2. **Hunted for indicators of compromise on every device.** On all 6 routers I checked for unknown or privileged users I had not created, unrecognized scripts, foreign schedulers, anomalous access logs, and change history. Result: no evidence of compromise; the only findings were my own failed logins and reboots from power outages.
3. **Updated the entire fleet to the fixed version.** Every device ended on RouterOS 7.24.5, verifying after reboot that network services, failover, and monitoring kept operating.
4. **Closed with monitoring.** Since then I review security disclosures for my stack (RouterOS, Docker, Prometheus, Grafana, Home Assistant, among others) daily and automatically, alerting only on high or critical findings.

## What this demonstrates

- Vulnerability management with judgment: real exposure first, indicators second, patch and verification last.
- Fleet inventory and control: knowing which devices exist, what version they run, and who can get in.
- Defensive design beforehand: VLAN segmentation and management with no public exposure turned a critical vulnerability into a controlled procedure, not an emergency.

Anonymized data: no company names, branches, addresses, or network identifiers.
