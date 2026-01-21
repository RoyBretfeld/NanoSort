"""
LLM Provider Scanner
====================
Automatically detects available LLM providers (OpenAI, Ollama, OpenRouter, etc.)
for use in Smart Organizer AI features.
"""

import os
import requests
import socket
from typing import Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LLMProvider:
    """Information about an LLM provider."""
    name: str
    type: str  # 'api', 'local', 'docker'
    available: bool
    endpoint: Optional[str] = None
    models: List[str] = None
    requires_api_key: bool = False
    
    def __post_init__(self):
        if self.models is None:
            self.models = []


class LLMScanner:
    """
    Scans system for available LLM providers.
    
    Supported providers:
        - OpenAI (API)
        - Ollama (Local)
        - OpenRouter (API)
        - Text-Generation-WebUI (Local/Docker)
        - LM Studio (Local)
    """
    
    def __init__(self):
        self.providers: Dict[str, LLMProvider] = {}
    
    def scan_all(self) -> Dict[str, LLMProvider]:
        """
        Scan for all supported LLM providers.
        
        Returns:
            Dictionary of provider name -> LLMProvider
        """
        self.providers.clear()
        
        # Check each provider type
        self._check_openai()
        self._check_ollama()
        self._check_openrouter()
        self._check_webui()
        self._check_lmstudio()
        
        return self.providers
    
    def _check_openai(self):
        """Check for OpenAI API availability."""
        api_key = os.environ.get('OPENAI_API_KEY')
        
        provider = LLMProvider(
            name="OpenAI",
            type="api",
            available=bool(api_key),
            endpoint="https://api.openai.com/v1",
            models=["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
            requires_api_key=True
        )
        
        self.providers["openai"] = provider
    
    def _check_ollama(self):
        """Check for Ollama (local LLM server)."""
        # Ollama default endpoint
        endpoint = "http://localhost:11434"
        
        available = False
        models = []
        
        try:
            # Try to connect to Ollama
            response = requests.get(f"{endpoint}/api/tags", timeout=2)
            
            if response.status_code == 200:
                available = True
                data = response.json()
                
                # Extract model names
                if 'models' in data:
                    models = [m['name'] for m in data['models']]
        
        except (requests.RequestException, socket.error):
            pass
        
        provider = LLMProvider(
            name="Ollama",
            type="local",
            available=available,
            endpoint=endpoint if available else None,
            models=models,
            requires_api_key=False
        )
        
        self.providers["ollama"] = provider
    
    def _check_openrouter(self):
        """Check for OpenRouter API."""
        api_key = os.environ.get('OPENROUTER_API_KEY')
        
        provider = LLMProvider(
            name="OpenRouter",
            type="api",
            available=bool(api_key),
            endpoint="https://openrouter.ai/api/v1",
            models=["openai/gpt-4o-mini", "anthropic/claude-3-haiku", "meta-llama/llama-3.1-8b-instruct"],
            requires_api_key=True
        )
        
        self.providers["openrouter"] = provider
    
    def _check_webui(self):
        """Check for Text-Generation-WebUI (oobabooga)."""
        # Common ports for WebUI
        ports = [5000, 5001, 7860]
        
        available = False
        endpoint = None
        
        for port in ports:
            test_endpoint = f"http://localhost:{port}"
            
            try:
                # Try to connect
                response = requests.get(f"{test_endpoint}/api/v1/model", timeout=2)
                
                if response.status_code in [200, 404]:  # 404 is ok, means server is running
                    available = True
                    endpoint = test_endpoint
                    break
            
            except (requests.RequestException, socket.error):
                continue
        
        provider = LLMProvider(
            name="Text-Generation-WebUI",
            type="local",
            available=available,
            endpoint=endpoint,
            models=["(Dynamic - loaded in WebUI)"],
            requires_api_key=False
        )
        
        self.providers["webui"] = provider
    
    def _check_lmstudio(self):
        """Check for LM Studio (local server)."""
        endpoint = "http://localhost:1234"
        
        available = False
        models = []
        
        try:
            # LM Studio uses OpenAI-compatible API
            response = requests.get(f"{endpoint}/v1/models", timeout=2)
            
            if response.status_code == 200:
                available = True
                data = response.json()
                
                if 'data' in data:
                    models = [m['id'] for m in data['data']]
        
        except (requests.RequestException, socket.error):
            pass
        
        provider = LLMProvider(
            name="LM Studio",
            type="local",
            available=available,
            endpoint=endpoint if available else None,
            models=models,
            requires_api_key=False
        )
        
        self.providers["lmstudio"] = provider
    
    def _check_port(self, port: int, timeout: float = 1.0) -> bool:
        """
        Check if a port is open on localhost.
        
        Args:
            port: Port number to check
            timeout: Connection timeout in seconds
            
        Returns:
            True if port is open
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result == 0
        except socket.error:
            return False
    
    def get_available_providers(self) -> List[LLMProvider]:
        """
        Get list of available providers.
        
        Returns:
            List of LLMProvider objects that are available
        """
        return [p for p in self.providers.values() if p.available]
    
    def get_recommended_provider(self) -> Optional[LLMProvider]:
        """
        Get recommended provider (prioritizes local, then API with keys).
        
        Returns:
            Recommended LLMProvider or None if none available
        """
        available = self.get_available_providers()
        
        if not available:
            return None
        
        # Priority order: Ollama > LM Studio > WebUI > OpenAI > OpenRouter
        priority = ["ollama", "lmstudio", "webui", "openai", "openrouter"]
        
        for provider_key in priority:
            if provider_key in self.providers and self.providers[provider_key].available:
                return self.providers[provider_key]
        
        # Fallback: first available
        return available[0]
    
    def query(self, prompt: str, provider_name: str = None, model: str = None) -> Optional[str]:
        """
        Sends a query to an LLM provider.
        
        Args:
            prompt: Technical prompt text.
            provider_name: Specific provider or None for auto-select.
            model: Specific model name or None for default.
            
        Returns:
            Generated text response or None if failed.
        """
        if provider_name:
            provider = self.providers.get(provider_name.lower())
        else:
            provider = self.get_recommended_provider()
            
        if not provider or not provider.available:
            return None
            
        # Dispatch to provider-specific handler
        if provider.name.lower() == "ollama":
            return self._query_ollama(provider, prompt, model)
        elif provider.name.lower() == "openai":
            return self._query_openai(provider, prompt, model)
        # Add other providers as needed
        
        return None

    def _query_ollama(self, provider: LLMProvider, prompt: str, model: str = None) -> Optional[str]:
        target_model = model if model else (provider.models[0] if provider.models else "llama3.2")
        
        payload = {
            "model": target_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3} # Low temp for categorization
        }
        
        try:
            # Reduce timeout to 5 seconds to prevent freezing
            resp = requests.post(f"{provider.endpoint}/api/generate", json=payload, timeout=5)
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
        except Exception as e:
            print(f"Ollama Query Error: {e}")
            
        return None

    def _query_openai(self, provider: LLMProvider, prompt: str, model: str = None) -> Optional[str]:
        target_model = model if model else "gpt-4o-mini"
        headers = {"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY')}"}
        
        payload = {
            "model": target_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        
        try:
            resp = requests.post(f"{provider.endpoint}/chat/completions", headers=headers, json=payload, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                return data['choices'][0]['message']['content'].strip()
        except Exception:
            pass
            
    def vision_query(self, prompt: str, image_path: str, model: str = "moondream") -> Optional[str]:
        """
        Sends a query with an image to a vision-capable LLM (via Ollama).
        """
        import base64
        
        # Ensure providers are scanned if not already done
        if not self.providers:
            self.scan_all()
            
        provider = self.providers.get("ollama")
        if not provider or not provider.available:
            return None
            
        try:
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')
                
            payload = {
                "model": model,
                "prompt": prompt,
                "images": [base64_image],
                "stream": False,
                "options": {"temperature": 0.2}
            }
            
            # Vision queries take longer, so 15s timeout
            resp = requests.post(f"{provider.endpoint}/api/generate", json=payload, timeout=15)
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
        except Exception as e:
            print(f"Vision Query Error: {e}")
            
        return None


    def format_scan_report(self) -> str:
        """
        Format a human-readable scan report.
        """
        report = "=" * 70 + "\n"
        report += " 🤖 LLM PROVIDER SCAN\n"
        report += "=" * 70 + "\n\n"
        
        available = self.get_available_providers()
        
        if not available:
            report += "❌ Keine LLM-Provider gefunden!\n"
        else:
            report += f"✅ Gefunden: {len(available)} verfügbare Provider\n\n"
            for provider in available:
                report += f"📡 {provider.name} ({provider.type})\n"
                if provider.models:
                    report += f"   Modelle: {', '.join(provider.models)}\n"
                report += "\n"
        
        return report

def main():
    """Standalone test for LLM Scanner."""
    scanner = LLMScanner()
    
    print("\n🔍 Scanne nach LLM-Providern...\n")
    providers = scanner.scan_all()
    
    # Print report
    print(scanner.format_scan_report())
    
    # Additional details for unavailable providers
    unavailable = [p for p in providers.values() if not p.available]
    
    if unavailable:
        print("\n⚠️  Nicht verfügbar:\n")
        for provider in unavailable:
            reason = "API-Key fehlt" if provider.requires_api_key else "Server nicht erreichbar"
            print(f"   • {provider.name}: {reason}")
        print()


if __name__ == "__main__":
    main()
