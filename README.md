# Server Monitor

This is a simple server monitor built for [NKD AI Lab](https://nkdailab.github.io/), deployed on the Ubuntu virtual machine of the NAS.

Currently only supported for Ubuntu.

## Installation

Create a new environment:
```bash
conda create -n server_monitor python=3.12
```

Install dependencies:
```bash
pip install -r requirements.txt
```

## Getting Started

- Rename the `demo.toml` to `config.toml` and modify the configuration.
- Modify the `schedule_scan.sh` and `web.sh` to your own configuration.
- Create a system job for schedule scanning: `sudo vim /etc/systemd/system/server-monitor-schedule-scan.service`

```
[Unit]
Description=Scheduled scan Lab servers
After=network.target

[Service]
ExecStart=bash /{YOUR_PATH}/schedule_scan.sh

[Install]
WantedBy=multi-user.target
```

- Start the schedule scanning job: `sudo systemctl start server-monitor-schedule-scan.service`
- Create a system job for web service: `sudo vim /etc/systemd/system/server-monitor-schedule-web.service`

```
[Unit]
Description=Web service of server monitor
After=network.target

[Service]
ExecStart=bash /{YOUR_PATH}/web.sh

[Install]
WantedBy=multi-user.target
```

- Start the web service job: `sudo systemctl start server-monitor-schedule-web.service`
- Visit the web service on: [http://{YOUR_IP}:18188/lab](http://10.16.116.59:18188/lab)
