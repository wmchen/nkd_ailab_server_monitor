import json
import os.path as osp
from pathlib import Path
from datetime import datetime

import pytz
from mlcbase import Logger, listdir, remove
from apscheduler.schedulers.background import BlockingScheduler

from monitor import ConfigFile, LinuxParser, display_gpu_info


def scan_and_save(config: ConfigFile, logger: Logger):
    now_time = datetime.now(tz=pytz.timezone(config.timezone))
    result = {"Log Time": now_time.strftime("%Y-%m-%d %H:%M:%S")}

    # parse all server
    for name in config.server.keys():
        parser = LinuxParser(name, config, logger)
        cpu_info = parser.cpu_info
        mem_info = parser.memory_info
        disk_info = parser.disk_info
        info = {
            "OS": parser.os_name,
            "IP": parser.ip_address,
            "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
            "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
            "DISK": f"Usage: {disk_info['used']}/{disk_info['total']} ({disk_info['percent']}), Avaiable: {disk_info['available']}",
            "GPU": display_gpu_info(parser.gpu_info)
        }
        result[name] = info
        parser.ssh.close()

    # delete old cache
    exist_cache = listdir(osp.join(root_dir, "log", "cache"))
    delete_cache = []
    while len(exist_cache) >= config.max_cache:
        delete_cache.append(exist_cache.pop(0))
    for path in delete_cache:
        remove(path, logger)

    # save
    with open(osp.join(root_dir, "log", "cache", f"{now_time.strftime('%Y-%m-%d_%H-%M-%S')}.json"), "w") as f:
        json.dump(result, f, indent=4, ensure_ascii=False)


root_dir = str(Path(__file__).parent)
config = ConfigFile(osp.join(root_dir, "config.toml")).config
now_time = datetime.now(tz=pytz.timezone(config.timezone)).strftime("%Y-%m-%d_%H-%M-%S")

logger = Logger()
logger.init_logger(save_path=osp.join(root_dir, "log", "logger", f"scan_{now_time}.log"), rotation="10 MB")

scheduler = BlockingScheduler()
scheduler.add_job(
    scan_and_save,
    "interval",
    minutes=config.scan_interval,
    args=[config, logger, ]
)
scheduler.start()
