import os.path as osp
import json
from pathlib import Path
from datetime import datetime

import pytz
from fastapi import FastAPI, HTTPException, Response
from json2html import json2html
from mlcbase import Logger, listdir, remove

from monitor import ConfigFile, LinuxParser, display_gpu_info


app = FastAPI()
root_dir = str(Path(__file__).parent)
config = ConfigFile(osp.join(root_dir, "config.toml")).config
logger = Logger()
logger.init_logger(osp.join(
    root_dir, "log", "logger",
    f"web_{datetime.now(tz=pytz.timezone(config.timezone)).strftime('%Y-%m-%d_%H-%M-%S')}.log"
))


@app.get("/lab")
async def get_lab_all_server():
    try:
        exist_cache = listdir(osp.join(root_dir, "log", "cache"))
        if len(exist_cache) > 0:
            with open(osp.join(root_dir, "log", "cache", exist_cache[-1])) as f:
                info = json.load(f)
        else:
            now_time = datetime.now(tz=pytz.timezone(config.timezone))
            info = {"Log Time": now_time.strftime("%Y-%m-%d %H:%M:%S")}
            # parse all server
            for name in config.server.keys():
                parser = LinuxParser(name, config, logger)
                cpu_info = parser.cpu_info
                mem_info = parser.memory_info
                disk_info = parser.disk_info
                server_info = {
                    "OS": parser.os_name,
                    "IP": parser.ip_address,
                    "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
                    "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
                    "DISK": f"Usage: {disk_info['used']}/{disk_info['total']} ({disk_info['percent']}), Avaiable: {disk_info['available']}",
                    "GPU": display_gpu_info(parser.gpu_info)
                }
                info[name] = server_info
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
                json.dump(info, f, indent=4, ensure_ascii=False)
            
        html_scripts = json2html.convert(info)
        return Response(content=html_scripts, media_type='text/html')
    except:
        return HTTPException(status_code=400, detail="Invalid request.")
    

@app.get("/lab/{server_name}")
async def get_lab_server_via_name(server_name: str):
    try:
        exist_cache = listdir(osp.join(root_dir, "log", "cache"))
        if len(exist_cache) > 0:
            with open(osp.join(root_dir, "log", "cache", exist_cache[-1])) as f:
                info = json.load(f)
            for name in config.server.keys():
                if name != server_name:
                    del info[name]
        else:
            now_time = datetime.now(tz=pytz.timezone(config.timezone))
            info = {"Log Time": now_time.strftime("%Y-%m-%d %H:%M:%S")}
            parser = LinuxParser(server_name, config, logger)
            cpu_info = parser.cpu_info
            mem_info = parser.memory_info
            disk_info = parser.disk_info
            server_info = {
                "OS": parser.os_name,
                "IP": parser.ip_address,
                "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
                "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
                "DISK": f"Usage: {disk_info['used']}/{disk_info['total']} ({disk_info['percent']}), Avaiable: {disk_info['available']}",
                "GPU": display_gpu_info(parser.gpu_info)
            }
            info[server_name] = server_info
            parser.ssh.close()

        html_scripts = json2html.convert(info)
        return Response(content=html_scripts, media_type='text/html')
    except:
        return HTTPException(status_code=400, detail="Invalid request.")


@app.get("/lab_force_update")
async def get_lab_all_server_force_update():
    try:
        now_time = datetime.now(tz=pytz.timezone(config.timezone)).strftime("%Y-%m-%d %H:%M:%S")
        info = {"Log Time": now_time}

        for name in config.server.keys():
            parser = LinuxParser(name, config, logger)
            cpu_info = parser.cpu_info
            mem_info = parser.memory_info
            disk_info = parser.disk_info
            server_info = {
                "OS": parser.os_name,
                "IP": parser.ip_address,
                "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
                "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
                "DISK": f"Usage: {disk_info['used']}/{disk_info['total']} ({disk_info['percent']}), Avaiable: {disk_info['available']}",
                "GPU": display_gpu_info(parser.gpu_info)
            }
            info[name] = server_info
            parser.ssh.close()
        
        html_scripts = json2html.convert(info)
        return Response(content=html_scripts, media_type='text/html')
    except:
        return HTTPException(status_code=400, detail="Invalid request.")
    

@app.get("/lab_force_update/{server_name}")
async def get_lab_server_via_name_force_update(server_name: str):
    try:
        now_time = datetime.now(tz=pytz.timezone(config.timezone)).strftime("%Y-%m-%d %H:%M:%S")
        info = {"Log Time": now_time}

        parser = LinuxParser(server_name, config, logger)
        cpu_info = parser.cpu_info
        mem_info = parser.memory_info
        disk_info = parser.disk_info
        server_info = {
            "OS": parser.os_name,
            "IP": parser.ip_address,
            "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
            "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
            "DISK": f"Usage: {disk_info['used']}/{disk_info['total']} ({disk_info['percent']}), Avaiable: {disk_info['available']}",
            "GPU": display_gpu_info(parser.gpu_info)
        }
        info[server_name] = server_info
        parser.ssh.close()
        
        html_scripts = json2html.convert(info)
        return Response(content=html_scripts, media_type='text/html')
    except:
        return HTTPException(status_code=400, detail="Invalid request.")
