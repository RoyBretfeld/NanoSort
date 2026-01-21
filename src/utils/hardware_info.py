"""
Hardware Info Module
====================
Reads system hardware information (CPU, RAM, Disks) using psutil.
"""

import psutil
import platform
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class DiskInfo:
    """Information about a disk partition."""
    device: str
    mountpoint: str
    total_gb: float
    used_gb: float
    free_gb: float
    percent_used: float


@dataclass
class SystemInfo:
    """Complete system hardware information."""
    # System
    os_name: str
    os_version: str
    hostname: str
    
    # CPU
    cpu_model: str
    cpu_cores: int
    cpu_threads: int
    cpu_percent: float
    
    # RAM
    ram_total_gb: float
    ram_used_gb: float
    ram_free_gb: float
    ram_percent: float
    
    # GPU
    gpu_model: Optional[str]
    gpu_load: Optional[float]
    gpu_mem_used: Optional[float]
    gpu_mem_total: Optional[float]
    
    # Disks
    disks: List[DiskInfo]


class HardwareScanner:
    """Scanner for system hardware information."""
    
    @staticmethod
    def get_gpu_info() -> Dict[str, any]:
        """
        Get GPU information (NVIDIA fallback).
        """
        import subprocess
        try:
            # Try calling nvidia-smi
            res = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                encoding='utf-8', timeout=1
            )
            name, load, used, total = res.strip().split(", ")
            return {
                'model': name,
                'load': float(load),
                'mem_used': float(used) / 1024, # GB
                'mem_total': float(total) / 1024 # GB
            }
        except Exception:
            return {
                'model': None,
                'load': 0,
                'mem_used': 0,
                'mem_total': 0
            }

    @staticmethod
    def get_cpu_info() -> Dict[str, any]:
        """
        Get CPU information.
        
        Returns:
            Dictionary with CPU details
        """
        return {
            'model': platform.processor() or 'Unknown CPU',
            'cores': psutil.cpu_count(logical=False) or 0,
            'threads': psutil.cpu_count(logical=True) or 0,
            'percent': psutil.cpu_percent(interval=1)
        }
    
    @staticmethod
    def get_ram_info() -> Dict[str, float]:
        """
        Get RAM information.
        
        Returns:
            Dictionary with RAM details (in GB)
        """
        mem = psutil.virtual_memory()
        return {
            'total_gb': mem.total / (1024**3),
            'used_gb': mem.used / (1024**3),
            'free_gb': mem.available / (1024**3),
            'percent': mem.percent
        }
    
    @staticmethod
    def get_disk_info() -> List[DiskInfo]:
        """
        Get disk partition information.
        
        Returns:
            List of DiskInfo objects
        """
        disks = []
        
        for partition in psutil.disk_partitions():
            try:
                # Skip removable/network drives
                if 'cdrom' in partition.opts or partition.fstype == '':
                    continue
                
                usage = psutil.disk_usage(partition.mountpoint)
                
                disks.append(DiskInfo(
                    device=partition.device,
                    mountpoint=partition.mountpoint,
                    total_gb=usage.total / (1024**3),
                    used_gb=usage.used / (1024**3),
                    free_gb=usage.free / (1024**3),
                    percent_used=usage.percent
                ))
            
            except (PermissionError, OSError):
                # Skip inaccessible drives
                continue
        
        return disks
    
    @classmethod
    def get_system_info(cls) -> SystemInfo:
        """
        Get complete system information.
        
        Returns:
            SystemInfo object with all hardware details
        """
        cpu = cls.get_cpu_info()
        ram = cls.get_ram_info()
        gpu = cls.get_gpu_info()
        disks = cls.get_disk_info()
        
        return SystemInfo(
            # System
            os_name=platform.system(),
            os_version=platform.version(),
            hostname=platform.node(),
            
            # CPU
            cpu_model=cpu['model'],
            cpu_cores=cpu['cores'],
            cpu_threads=cpu['threads'],
            cpu_percent=cpu['percent'],
            
            # RAM
            ram_total_gb=ram['total_gb'],
            ram_used_gb=ram['used_gb'],
            ram_free_gb=ram['free_gb'],
            ram_percent=ram['percent'],
            
            # GPU
            gpu_model=gpu['model'],
            gpu_load=gpu['load'],
            gpu_mem_used=gpu['mem_used'],
            gpu_mem_total=gpu['mem_total'],
            
            # Disks
            disks=disks
        )
