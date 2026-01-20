"""
Telemetry Store: Saves video recordings, HAR files, and console logs
"""
from typing import Dict, Any, Optional
import os
import json
from datetime import datetime
from pathlib import Path
from ..config import SentinelConfig


class TelemetryStore:
    """Stores telemetry data for test runs"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
        self.telemetry_dir = Path(config.telemetry_dir)
        self.telemetry_dir.mkdir(parents=True, exist_ok=True)
        self.current_run_id: Optional[str] = None
    
    def start_run(self, run_metadata: Dict[str, Any]) -> str:
        """Start a new test run"""
        self.current_run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        run_dir = self.telemetry_dir / self.current_run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        
        # Save metadata
        metadata_file = run_dir / "metadata.json"
        with open(metadata_file, "w") as f:
            json.dump(run_metadata, f, indent=2)
        
        return self.current_run_id
    
    async def save_screenshot(self, screenshot: bytes, step_name: str):
        """Save screenshot"""
        if not self.current_run_id:
            return
        
        run_dir = self.telemetry_dir / self.current_run_id
        screenshot_file = run_dir / f"screenshot_{step_name}.png"
        with open(screenshot_file, "wb") as f:
            f.write(screenshot)
    
    async def save_har(self, har_data: Dict[str, Any], step_name: str):
        """Save HAR file"""
        if not self.current_run_id:
            return
        
        run_dir = self.telemetry_dir / self.current_run_id
        har_file = run_dir / f"har_{step_name}.json"
        with open(har_file, "w") as f:
            json.dump(har_data, f, indent=2)
    
    async def save_console_logs(self, logs: List[Dict[str, Any]], step_name: str):
        """Save console logs"""
        if not self.current_run_id:
            return
        
        run_dir = self.telemetry_dir / self.current_run_id
        logs_file = run_dir / f"console_{step_name}.json"
        with open(logs_file, "w") as f:
            json.dump(logs, f, indent=2)
    
    async def save_video(self, video_path: str):
        """Save video recording"""
        if not self.current_run_id:
            return
        
        run_dir = self.telemetry_dir / self.current_run_id
        video_file = run_dir / "recording.webm"
        
        # Copy video file
        import shutil
        if os.path.exists(video_path):
            shutil.copy(video_path, video_file)
    
    def save_test_results(self, results: Dict[str, Any]):
        """Save final test results"""
        if not self.current_run_id:
            return
        
        run_dir = self.telemetry_dir / self.current_run_id
        results_file = run_dir / "results.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)
    
    def get_run_path(self) -> Optional[Path]:
        """Get path to current run directory"""
        if not self.current_run_id:
            return None
        return self.telemetry_dir / self.current_run_id
