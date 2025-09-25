import time
import json
from mlcbase import Logger, SSH, load_xml, remove
from .config import ConfigFile


class LinuxParser:
    def __init__(self, name: str, config: ConfigFile, logger: Logger):
        self.name = name
        self.config = config
        self.logger = logger
        self.ssh = self.connect()
    
    def connect(self):
        ssh = SSH(
            host=self.config.server[self.name].ip,
            port=self.config.server[self.name].port,
            user=self.config.server[self.name].user,
            password=self.config.server[self.name].password,
            timeout=self.config.timeout,
            logger=self.logger
        )
        if ssh is None:
            self.logger.error(f"Failed to connect to server '{self.name}'")
        return ssh

    @property
    def ip_address(self):
        return self.config.server[self.name].ip
    
    @property
    def os_name(self):
        self.logger.info(f"Getting OS name of server '{self.name}'")
        if self.ssh is None:
            return None
        else:
            try:
                start_time = time.time()
                info, _  = self.ssh.execute("cat /etc/os-release")
                info = info.split("\n")
                for line in info:
                    if line.startswith("PRETTY_NAME"):
                        line = line.split("=")[1].strip('"')
                        end_time = time.time()
                        self.logger.success(f"Finished in {end_time - start_time} seconds")
                        return line
            except Exception as e:
                self.logger.error(f"Failed to get OS name of server '{self.name}': {str(e)}")
                return None
    
    @property
    def cpu_info(self):
        self.logger.info(f"Getting CPU info of server '{self.name}'")
        if self.ssh is None:
            return None
        else:
            try:
                start_time = time.time()
                
                info, _  = self.ssh.execute("cat /proc/cpuinfo | grep 'model name' -m 1")
                name = info.split("\n")[0].split(":")[1].strip()

                info, _  = self.ssh.execute("cat /proc/cpuinfo | grep 'cpu cores' -m 1")
                cores = info.split("\n")[0].split(":")[1].strip()

                end_time = time.time()
                self.logger.success(f"Finished in {end_time - start_time} seconds")
                return dict(name=name, num_cores=int(cores))
            except Exception as e:
                self.logger.error(f"Failed to get CPU info of server '{self.name}': {str(e)}")
                return None
        
    @property
    def memory_info(self):
        self.logger.info(f"Getting RAM info of server '{self.name}'")
        if self.ssh is None:
            return None
        else:
            try:
                start_time = time.time()

                info, _  = self.ssh.execute("vmstat -s | grep 'total memory'")
                total_mem = info.split("\n")[0].strip().split(" ")[0]
                total_mem = int(total_mem) / 1024 / 1024  # GB
                total_mem = round(total_mem)

                info, _  = self.ssh.execute("vmstat -s | grep 'used memory'")
                used_mem = info.split("\n")[0].strip().split(" ")[0]
                used_mem = int(used_mem) / 1024 / 1024  # GB
                used_mem = round(used_mem)
                
                end_time = time.time()
                self.logger.success(f"Finished in {end_time - start_time} seconds")
                return dict(total=total_mem, used=used_mem)
            except Exception as e:
                self.logger.error(f"Failed to get memory info of server '{self.name}': {str(e)}")
                return None
            
    @property
    def disk_info(self):
        self.logger.info(f"Getting disk utilization of server '{self.name}'")
        if self.ssh is None:
            return None
        else:
            try:
                start_time = time.time()

                info, _  = self.ssh.execute("df -h")
                info = info.strip().split("\n")
                for line in info:
                    line = line.split(" ")
                    while "" in line:
                        line.remove("")
                    if line[-1] == "/":
                        total = line[1]
                        used = line[2]
                        available = line[3]
                        percent = line[4]
                        break
                
                end_time = time.time()
                self.logger.success(f"Finished in {end_time - start_time} seconds")
                return dict(total=total, used=used, available=available, percent=percent)
            except Exception as e:
                self.logger.error(f"Failed to get disk utilization of server '{self.name}': {str(e)}")
                return None

    @property
    def gpu_info(self):
        self.logger.info(f"Getting GPU info of server '{self.name}'")
        if self.ssh is None:
            return None
        else:
            try:
                start_time = time.time()

                out, _ = self.ssh.execute(f"timeout {self.config.timeout} nvidia-smi -q -x")
                with open("gpu_cache.xml", "w") as f:
                    f.write(out)
                gpu_info = load_xml("gpu_cache.xml", self.logger)["nvidia_smi_log"]
                remove("gpu_cache.xml", self.logger)

                driver_version = gpu_info["driver_version"]
                cuda_version = gpu_info["cuda_version"]
                num_gpu = int(gpu_info["attached_gpus"])
                output = {
                    "driver_version": driver_version,
                    "cuda_version": cuda_version,
                    "num_gpu": num_gpu,
                    "gpu": [],
                }
                for index in range(num_gpu):
                    # parse gpu info
                    info, _ = self.ssh.execute(
                        f"nvidia-smi -i {index} --format=csv,noheader,nounits "
                        "--query-gpu=index,name,gpu_bus_id,fan.speed,temperature.gpu,power.draw,power.limit,memory.total,memory.used,utilization.gpu"
                    )
                    info = info.strip().split(", ")
                    gpu_id = info[0]
                    product_name = info[1]
                    bus_id = info[2]
                    fan_speed = info[3]
                    temperature = info[4]
                    power_draw = info[5]
                    power_limit = info[6]
                    total_memory = info[7]
                    used_memory = info[8]
                    utilization = info[9]
                    device_info = {
                        "gpu_id": gpu_id,
                        "product_name": product_name,
                        "bus_id": bus_id,
                        "fan_speed": fan_speed,
                        "temperature": temperature,
                        "power_draw": power_draw,
                        "power_limit": power_limit,
                        "total_memory": total_memory,
                        "used_memory": used_memory,
                        "utilization": utilization,
                        "processes": None,
                        "status": "FREE"
                    }

                    # parse process info
                    info, _ = self.ssh.execute(f"nvidia-smi -i {index} --format=csv,noheader,nounits --query-compute-apps=pid,used_memory")
                    info = info.strip()
                    if info != "":
                        device_info["status"] = "BUSY"
                        device_info["processes"] = []
                        info = info.split("\n")
                        for p_info in info:
                            pid, p_used_memory = p_info.split(", ")

                            out, _ = self.ssh.execute(f"ps -p {pid} -o user=,%cpu=,%mem=,etime=")
                            out = out.strip().split(" ")
                            while "" in out:
                                out.remove("")
                            p_user, p_cpu_util, p_mem_util, p_elapsed = out

                            out, _ = self.ssh.execute(f"ps -p {pid} -o args=")
                            p_args = out.strip()
                            
                            out, _ = self.ssh.execute(f"timeout 1 nvidia-smi pmon -i {index} -s u")
                            out = out.strip().split("\n")
                            del out[0]
                            del out[0]
                            for line in out:
                                line = line.split(" ")
                                while "" in line:
                                    line.remove("")
                                if line[1] == pid:
                                    p_type = line[2]
                                    p_gpu_util = line[3]
                                    break
                            
                            device_info["processes"].append({
                                "pid": pid,
                                "user": p_user,
                                "cpu_util": p_cpu_util,
                                "mem_util": p_mem_util,
                                "compute_type": p_type,
                                "gpu_util": p_gpu_util,
                                "gpu_used_mem": p_used_memory,
                                "args": p_args,
                                "elapsed": p_elapsed,
                            })
                    
                    output["gpu"].append(device_info)
                
                end_time = time.time()
                self.logger.success(f"Finished in {end_time - start_time} seconds")
                return output
            except Exception as e:
                self.logger.error(f"Failed to get GPU info of server '{self.name}': {str(e)}")
                return None
            
    def close(self):
        if self.ssh is not None:
            self.ssh.close()
    
    def __str__(self):
        cpu_info = self.cpu_info
        mem_info = self.memory_info
        info = {
            "OS": self.os_name,
            "IP": self.ip_address,
            "CPU": f"{cpu_info['name']} (Cores: {cpu_info['num_cores']})",
            "RAM": f"{mem_info['used']} / {mem_info['total']} GB",
            "GPU": self.gpu_info
        }
        return json.dumps(info, indent=4)


def display_gpu_info(gpu_info):
    display = {
        "Driver": gpu_info["driver_version"],
        "CUDA": gpu_info["cuda_version"],
        "GPU Count": gpu_info["num_gpu"],
        "Devices": []
    }
    
    for gpu in gpu_info["gpu"]:
        device = {
            "ID": gpu["gpu_id"],
            "Name": gpu["product_name"],
            "Bus ID": gpu["bus_id"],
            "Fan": gpu["fan_speed"],
            "Temperature": gpu["temperature"],
            "Power": f'{gpu["power_draw"]} / {gpu["power_limit"]} W',
            "Memory": f'{gpu["used_memory"]} / {gpu["total_memory"]} MB',
            "Util (%)": gpu["utilization"],
            "Processes": None,
            "Status": gpu["status"]
        }
        if gpu["processes"] is not None:
            device["Processes"] = []
            for p in gpu["processes"]:
                device["Processes"].append({
                    "PID": p["pid"],
                    "User": p["user"],
                    "CPU (%)": p["cpu_util"],
                    "Mem (%)": p["mem_util"],
                    "Type": p["compute_type"],
                    "GPU Mem": f'{p["gpu_used_mem"]} MB',
                    "GPU (%)": p["gpu_util"],
                    "Args": p["args"],
                    "Elapsed": p["elapsed"]
                })
        display["Devices"].append(device)
    
    return display
