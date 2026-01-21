"""
Intelligent Disk Manager - GUI Application (Tab-Based)
=======================================================
Modern GUI with tabs: Cleaning Mode + Organization Mode
"""

import sys
from pathlib import Path
import customtkinter as ctk
from typing import Dict, List
import threading
from tkinter import filedialog

# Add parent to path
# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.version import __version__, APP_NAME
from src.utils.hardware_info import HardwareScanner, DiskInfo
from src.utils.llm_scanner import LLMScanner
from src.modules.temp_cleaner import TempCleaner
from src.modules.browser_cleaner import BrowserCleaner
from src.modules.system_cleaner import SystemCleaner
from src.modules.smart_organizer import SmartOrganizer
from src.core.base_cleaner import ScanResult
from src.gui.widgets import CollapsibleFrame
from src.gui.visual_dashboard import VisualDashboardFrame


# Set custom steel-blue metallic theme
ctk.set_appearance_mode("dark")
theme_path = Path(__file__).parent / "steel_blue_theme.json"
ctk.set_default_color_theme(str(theme_path))


class DiskManagerApp(ctk.CTk):
    """Main application window with tab-based interface."""
    
    def __init__(self):
        super().__init__()
        
        # Window configuration
        self.title(f"{APP_NAME} v{__version__}")
        self.geometry("1400x950") # Larger window for larger dashboard
        self.minsize(1200, 850)
        
        # Data storage
        self.system_info = None
        self.scan_results: Dict[str, List[ScanResult]] = {}
        self.initial_disk_info: Dict[str, DiskInfo] = {}
        
        # LLM Scanner
        self.llm_scanner = LLMScanner()
        self.llm_providers = {}
        self.selected_llm_provider = None  # Currently selected provider
        self.selected_llm_model = None  # Currently selected model name
        
        # Organizer data
        self.organizer = SmartOrganizer(scanner=self.llm_scanner)
        self.organizer_plan = {}
        self.source_folder = None
        
        # Initialize cleaners
        self.cleaners = {
            "Temp Cleaner": TempCleaner(),
            "Browser Cleaner": BrowserCleaner(),
            "System Cleaner": SystemCleaner()
        }
        
        # Build UI
        self._create_ui()
        
        # Load hardware info & scan LLMs
        self.refresh_hardware_info()
    
    def _create_ui(self):
        """Create the main UI layout with tabs."""
        
        # ═══════════════════════════════════════════════════════════
        # HEADER: System Monitor (Always Visible) - TWO CARDS
        # ═══════════════════════════════════════════════════════════
        self.hardware_frame = ctk.CTkFrame(
            self,
            corner_radius=10,
            border_width=2,
            border_color=("#5C8CB8", "#36698F")
        )
        self.hardware_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        # Title
        title_label = ctk.CTkLabel(
            self.hardware_frame,
            text="⚙ SYSTEM MONITOR",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("#2B5A7F", "#7FA8CC")
        )
        title_label.pack(pady=(15, 5))
        
        # Container for two cards
        cards_container = ctk.CTkFrame(self.hardware_frame, fg_color="transparent")
        cards_container.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # ─────────────────────────────────────────────────────────
        # CARD 1: Hardware Info (Left)
        # ─────────────────────────────────────────────────────────
        hw_card = ctk.CTkFrame(
            cards_container,
            corner_radius=12,
            border_width=1,
            border_color=("#8B9AA8", "#2C3844")
        )
        hw_card.pack(side="left", fill="both", expand=True, padx=(0, 7))
        
        hw_title = ctk.CTkLabel(
            hw_card,
            text="💻 SYSTEM STATUS",
            font=ctk.CTkFont(size=24, weight="bold"), # MEGA SIZE
            text_color=("#2B5A7F", "#7FA8CC")
        )
        hw_title.pack(pady=(15, 10))
        
        self.hw_info_frame = ctk.CTkFrame(hw_card, fg_color="transparent")
        self.hw_info_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        # ─────────────────────────────────────────────────────────
        # CARD 2: AI Scanner (Right)
        # ─────────────────────────────────────────────────────────
        ai_card = ctk.CTkFrame(
            cards_container,
            corner_radius=12,
            border_width=1,
            border_color=("#8B9AA8", "#2C3844")
        )
        ai_card.pack(side="right", fill="both", expand=True, padx=(7, 0))
        
        ai_title = ctk.CTkLabel(
            ai_card,
            text="🤖 KI ENGINE",
            font=ctk.CTkFont(size=24, weight="bold"), # MEGA SIZE
            text_color=("#2B5A7F", "#7FA8CC")
        )
        ai_title.pack(pady=(15, 10))
        
        self.ai_info_frame = ctk.CTkFrame(ai_card, fg_color="transparent")
        self.ai_info_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        # ═══════════════════════════════════════════════════════════
        # TAB VIEW: Reinigungs-Modus | Ordnungs-Modus
        # ═══════════════════════════════════════════════════════════
        self.tabview = ctk.CTkTabview(
            self,
            corner_radius=10,
            border_width=2,
            border_color=("#5C8CB8", "#36698F"),
            segmented_button_fg_color=("#4A7BA7", "#2B5A7F"),
            segmented_button_selected_color=("#3D6A91", "#234B6B"),
            segmented_button_unselected_color=("#5C8CB8", "#36698F")
        )
        self.tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Create tabs
        self.tab_cleaning = self.tabview.add("🧹 REINIGUNGS-MODUS")
        self.tab_organizer = self.tabview.add("📁 ORDNUNGS-MODUS")
        self.tab_google_photos = self.tabview.add("📸 GOOGLE FOTOS")
        
        # Setup tab content
        self._create_cleaning_tab()
        self._create_organizer_tab()
        self._create_google_photos_tab()
        
        # ═══════════════════════════════════════════════════════════
        # FOOTER ACTION BUTTONS
        # ═══════════════════════════════════════════════════════════
        self.action_frame = ctk.CTkFrame(
            self,
            corner_radius=10,
            border_width=2,
            border_color=("#5C8CB8", "#36698F")
        )
        self.action_frame.pack(fill="x", padx=20, pady=(10, 20))
        
        # Create button sets for each tab
        self._create_cleaning_buttons()
        # Note: Organizer buttons are now integrated into the Visual Dashboard
        
        # Show cleaning buttons by default
        self.current_button_set = "cleaning"
        self._show_button_set("cleaning")
        
        # Bind tab change event
        self.tabview.configure(command=self._on_tab_changed)
        
        # Set default tab to Organizer
        self.tabview.set("📁 ORDNUNGS-MODUS")
        self._on_tab_changed()
    
    def _create_cleaning_tab(self):
        """Create content for cleaning mode tab."""
        # Scrollable container
        self.scrollable_frame = ctk.CTkScrollableFrame(
            self.tab_cleaning,
            fg_color="transparent"
        )
        self.scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Disk Overview Section
        self.disk_section = CollapsibleFrame(
            self.scrollable_frame,
            title="💾 FESTPLATTEN (Vorher/Nachher)"
        )
        self.disk_section.pack(fill="x", pady=(0, 10))
        
        self.disk_content = self.disk_section.content_frame
        self.disk_widgets = {}
        
        # Cleaner Modules Section
        self.cleaner_section = CollapsibleFrame(
            self.scrollable_frame,
            title="🧹 CLEANER MODULE"
        )
        self.cleaner_section.pack(fill="x")
        
        self.cleaner_content = self.cleaner_section.content_frame
        
        # Module cards
        for name, cleaner in self.cleaners.items():
            frame = ctk.CTkFrame(self.cleaner_content)
            frame.pack(fill="x", pady=5)
            
            lbl = ctk.CTkLabel(frame, text=name, font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=10, pady=10)
            
            status_lbl = ctk.CTkLabel(frame, text="Bereit zum Scannen", text_color="gray")
            status_lbl.pack(side="right", padx=10)
            
            # Store ref to update status later
            cleaner.status_label = status_lbl
    
    def _create_organizer_tab(self):
        """
        Create content for organizer tab.
        Uses the new VisualDashboardFrame.
        """
        self.visual_dashboard = VisualDashboardFrame(
            self.tab_organizer, 
            organizer=self.organizer,
            fg_color="transparent"
        )
        self.visual_dashboard.pack(fill="both", expand=True)
    
    def _create_google_photos_tab(self):
        """Create Google Photos tab content (placeholder for now)."""
        # Header
        header = ctk.CTkFrame(self.tab_google_photos, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(
            header,
            text="📸 Google Photos Integration",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            header,
            text="Synchronisiere und organisiere deine Google Photos Bibliothek",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        ).pack(anchor="w", pady=(5, 0))
        
        # Main Content Frame
        content = ctk.CTkFrame(self.tab_google_photos)
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Placeholder Info
        placeholder_frame = ctk.CTkFrame(content, fg_color="#2B2B2B")
        placeholder_frame.pack(expand=True, pady=50)
        
        ctk.CTkLabel(
            placeholder_frame,
            text="🚧",
            font=ctk.CTkFont(size=80)
        ).pack(pady=20)
        
        ctk.CTkLabel(
            placeholder_frame,
            text="In Entwicklung",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack()
        
        ctk.CTkLabel(
            placeholder_frame,
            text="Hier entsteht die Google Photos Integration",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        ).pack(pady=(5, 30), padx=40)
        
        # Future Features Preview
        features_text = (
            "Geplante Features:\n\n"
            "✓ Google Photos API Verbindung\n"
            "✓ Automatische Synchronisation\n"
            "✓ Duplikat-Erkennung\n"
            "✓ Massendownload & Organisation\n"
            "✓ EXIF-Daten Analyse\n"
            "✓ Jahr/Kategorie basierte Sortierung"
        )
        
        ctk.CTkLabel(
            placeholder_frame,
            text=features_text,
            font=ctk.CTkFont(size=12),
            justify="left",
            text_color="#A0A0A0"
        ).pack(padx=40, pady=(0, 30))
    
    def _create_cleaning_buttons(self):
        """Create button set for cleaning mode."""
        self.cleaning_buttons = ctk.CTkFrame(self.action_frame, fg_color="transparent")
        self.cleaning_buttons.pack(fill="both", expand=True) # Ensure this is packed!
        
        # Scan button
        self.scan_button = ctk.CTkButton(
            self.cleaning_buttons,
            text="🔍 SCAN STARTEN",
            command=self.start_scan,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=("#4A7BA7", "#2B5A7F"),
            hover_color=("#3D6A91", "#234B6B"),
            border_width=2,
            border_color=("#5C8CB8", "#36698F")
        )
        self.scan_button.pack(side="left", padx=10, pady=10, fill="x", expand=True)
        
        # Clean button
        self.clean_button = ctk.CTkButton(
            self.cleaning_buttons,
            text="✓ BEREINIGEN",
            command=self.start_clean,
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=("#2fa572", "#1e7350"),
            hover_color=("#278a5f", "#106a43"),
            border_width=2,
            border_color=("#3eb87e", "#2a8a5e"),
            state="disabled"
        )
        self.clean_button.pack(side="left", padx=10, pady=10, fill="x", expand=True)
        
        # Refresh button
        refresh_button = ctk.CTkButton(
            self.cleaning_buttons,
            text="🔄 AKTUALISIEREN",
            command=self.refresh_hardware_info,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("gray60", "gray40"),
            width=180
        )
        refresh_button.pack(side="right", padx=10, pady=10)

        # ═══════════════════════════════════════════════════════════
        # FOOTER
        # ═══════════════════════════════════════════════════════════
        self.footer = ctk.CTkFrame(self, height=30, fg_color="transparent")
        self.footer.pack(side="bottom", fill="x", padx=20, pady=(0, 10))
        
        # Version links
        self.version_label = ctk.CTkLabel(
            self.footer, 
            text=f"{APP_NAME} v{__version__}", 
            text_color="gray50", font=("Arial", 10)
        )
        self.version_label.pack(side="left")
        
        # Credits rechts
        self.credits_btn = ctk.CTkButton(
            self.footer,
            text="👨‍💻 Developed by RH-IT", 
            fg_color="transparent",
            text_color="gray50",
            width=0,
            font=("Arial", 11, "bold"),
            command=lambda: print("Credits clicked")
        )
        self.credits_btn.pack(side="right")
    
    def _show_button_set(self, mode: str):
        """Show appropriate button set for current tab."""
        if mode == "cleaning":
            # Show the entire Action Frame
            self.action_frame.pack(fill="x", padx=20, pady=(10, 20), after=self.tabview)
        else:
            # Hide the entire Action Frame (for Organizer/Dashboard)
            self.action_frame.pack_forget()
    
    def _on_tab_changed(self):
        """Handle tab change event."""
        current_tab = self.tabview.get()
        
        if "REINIGUNGS" in current_tab:
            self._show_button_set("cleaning")
        elif "ORDNUNGS" in current_tab:
            self._show_button_set("organizer")
    
    # ═══════════════════════════════════════════════════════════
    # Cleaning Mode Methods (from original app.py)
    # ═══════════════════════════════════════════════════════════
    
    def _create_module_card(self, parent, module_name: str):
        """Create a card for a cleaner module."""
        card = ctk.CTkFrame(parent, corner_radius=8)
        card.pack(fill="x", pady=5)
        
        name_label = ctk.CTkLabel(
            card,
            text=module_name,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        name_label.pack(fill="x", padx=15, pady=(10, 5))
        
        status_label = ctk.CTkLabel(
            card,
            text="Bereit zum Scannen",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w"
        )
        status_label.pack(fill="x", padx=15, pady=(0, 10))
        
        return {
            'frame': card,
            'name_label': name_label,
            'status_label': status_label
        }
    
    def refresh_hardware_info(self):
        """Refresh hardware information periodically (dynamic mode)."""
        self.system_info = HardwareScanner.get_system_info()
        
        # Clear frame but keep it efficient
        for widget in self.hw_info_frame.winfo_children():
            widget.destroy()
            
        # 🖥️ CPU Section
        cpu_box = ctk.CTkFrame(self.hw_info_frame, fg_color="transparent")
        cpu_box.pack(fill="x", pady=5)
        
        ctk.CTkLabel(
            cpu_box, 
            text=f"CPU: {self.system_info.cpu_model[:40]}", 
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w"
        ).pack(side="top", fill="x")
        
        cpu_bar = ctk.CTkProgressBar(cpu_box, height=12, progress_color="#3498db")
        cpu_bar.pack(fill="x", pady=(2, 0))
        cpu_bar.set(self.system_info.cpu_percent / 100)
        
        ctk.CTkLabel(
            cpu_box, 
            text=f"{self.system_info.cpu_cores} Kerne / {self.system_info.cpu_threads} Threads @ {self.system_info.cpu_percent}%",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).pack(side="top", anchor="e")

        # 🧠 RAM Section
        ram_box = ctk.CTkFrame(self.hw_info_frame, fg_color="transparent")
        ram_box.pack(fill="x", pady=5)
        
        ctk.CTkLabel(
            ram_box, 
            text=f"RAM: {self.system_info.ram_used_gb:.1f} / {self.system_info.ram_total_gb:.1f} GB", 
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w"
        ).pack(side="top", fill="x")
        
        ram_bar = ctk.CTkProgressBar(ram_box, height=12, progress_color="#9b59b6")
        ram_bar.pack(fill="x", pady=(2, 0))
        ram_bar.set(self.system_info.ram_percent / 100)

        # 🎮 GPU Section (RTX Detection)
        if self.system_info.gpu_model:
            gpu_box = ctk.CTkFrame(self.hw_info_frame, fg_color="transparent")
            gpu_box.pack(fill="x", pady=5)
            
            ctk.CTkLabel(
                gpu_box, 
                text=f"GPU: {self.system_info.gpu_model}", 
                font=ctk.CTkFont(size=16, weight="bold"),
                anchor="w"
            ).pack(side="top", fill="x")
            
            gpu_bar = ctk.CTkProgressBar(gpu_box, height=12, progress_color="#27ae60")
            gpu_bar.pack(fill="x", pady=(2, 0))
            gpu_bar.set(self.system_info.gpu_load / 100)
            
            ctk.CTkLabel(
                gpu_box, 
                text=f"VRAM: {self.system_info.gpu_mem_used:.1f} / {self.system_info.gpu_mem_total:.1f} GB @ {self.system_info.gpu_load}% Load",
                font=ctk.CTkFont(size=12),
                text_color="gray"
            ).pack(side="top", anchor="e")

        # LLM Scan (only once or manually)
        if not self.llm_providers:
            self.refresh_ai_scanner()
            
        # Schedule next update (2 seconds for that "movement" feel)
        self.after(2000, self.refresh_hardware_info)

    def refresh_ai_scanner(self):
        """Initial background scan for LLM providers."""
        for widget in self.ai_info_frame.winfo_children():
            widget.destroy()
            
        def scan_llm():
            self.llm_providers = self.llm_scanner.scan_all()
            self.after(0, self._update_ai_display)
        
        threading.Thread(target=scan_llm, daemon=True).start()
        
        ctk.CTkLabel(
            self.ai_info_frame,
            text="🔍 Scanne lokale & cloud LLMs...",
            font=ctk.CTkFont(size=14)
        ).pack(pady=40)
    
    def _update_ai_display(self):
        """Update AI Scanner card with scan results and selection."""
        for widget in self.ai_info_frame.winfo_children():
            widget.destroy()
        
        ai_frame = ctk.CTkFrame(self.ai_info_frame, fg_color="transparent")
        ai_frame.pack(fill="both", expand=True)
        
        available = self.llm_scanner.get_available_providers()
        
        if not available:
            no_llm_label = ctk.CTkLabel(
                ai_frame,
                text="❌ Keine LLMs gefunden",
                font=ctk.CTkFont(size=10),
                text_color=("gray40", "gray60"),
                anchor="w"
            )
            no_llm_label.pack(fill="x", pady=2)
            
            help_label = ctk.CTkLabel(
                ai_frame,
                text="Installiere Ollama oder\nsetze OPENAI_API_KEY",
                font=ctk.CTkFont(size=9),
                text_color=("gray50", "gray70"),
                anchor="w"
            )
            help_label.pack(fill="x", pady=2)
        else:
            # Auto-select recommended provider/model if none selected
            if not self.selected_llm_model:
                recommended = self.llm_scanner.get_recommended_provider()
                if recommended and recommended.models:
                    self.selected_llm_provider = recommended.name
                    self.selected_llm_model = recommended.models[0]  # First model
            
            # Radio button variable (unique ID: provider_model)
            selected_value = f"{self.selected_llm_provider}_{self.selected_llm_model}" if self.selected_llm_model else ""
            self.llm_radio_var = ctk.StringVar(value=selected_value)
            
            # Show available providers and their models
            for i, provider in enumerate(available[:4]):  # Max 4 providers
                # Provider header (no radio button, just label)
                provider_header = ctk.CTkLabel(
                    ai_frame,
                    text=f"{'✅' if provider.type == 'local' else '🔑'} {provider.name}",
                    font=ctk.CTkFont(size=16, weight="bold"), # BIGGER
                    text_color=("gray10", "gray90"),
                    anchor="w"
                )
                provider_header.pack(fill="x", pady=(5 if i > 0 else 0, 2))
                
                # Show individual models with radio buttons
                if provider.models:
                    # Show first 3 models
                    for model_name in provider.models[:3]:
                        # Container for model
                        model_container = ctk.CTkFrame(ai_frame, fg_color="transparent")
                        model_container.pack(fill="x", pady=1, padx=(10, 0))
                        
                        # Unique value for this model
                        model_value = f"{provider.name}_{model_name}"
                        is_selected = (model_value == f"{self.selected_llm_provider}_{self.selected_llm_model}")
                        
                        # Radio button for model
                        radio = ctk.CTkRadioButton(
                            model_container,
                            text="",
                            variable=self.llm_radio_var,
                            value=model_value,
                            width=20,
                            radiobutton_width=14,
                            radiobutton_height=14,
                            command=lambda p=provider, m=model_name: self._select_llm_model(p, m)
                        )
                        radio.pack(side="left", padx=(0, 5))
                        
                        # Model name
                        display_name = model_name
                        if len(display_name) > 30:
                            display_name = display_name[:27] + "..."
                        
                        model_label = ctk.CTkLabel(
                            model_container,
                            text=display_name,
                            font=ctk.CTkFont(size=14, weight="bold" if is_selected else "normal"),
                            text_color=("#2fa572", "#1e7350") if is_selected else ("gray30", "gray70"),
                            anchor="w"
                        )
                        model_label.pack(side="left", fill="x")
                    
                    # Show "and X more" if there are more models
                    if len(provider.models) > 3:
                        more_label = ctk.CTkLabel(
                            ai_frame,
                            text=f"   ... +{len(provider.models) - 3} weitere Modelle",
                            font=ctk.CTkFont(size=11),
                            text_color=("gray50", "gray70"),
                            anchor="w"
                        )
                        more_label.pack(fill="x", padx=(10, 0), pady=(0, 5))

            
            # Show selection summary
            if self.selected_llm_model:
                summary_label = ctk.CTkLabel(
                    ai_frame,
                    text=f"💡 AKTIVE KI: {self.selected_llm_model}",
                    font=ctk.CTkFont(size=14, weight="bold"),
                    text_color=("#2fa572", "#1e7350"),
                    anchor="w"
                )
                summary_label.pack(fill="x", pady=(15, 0))
    
    def _select_llm_model(self, provider, model_name):
        """Handle LLM model selection."""
        self.selected_llm_provider = provider.name
        self.selected_llm_model = model_name
        print(f"[AI] Ausgewähltes Modell: {provider.name} -> {model_name}")
        # Refresh display to update colors
        self._update_ai_display()


    
    def _update_disk_overview(self):
        """Update disk overview with dual progress bars."""
        for widget in self.disk_content.winfo_children():
            widget.destroy()
        
        self.disk_widgets.clear()
        
        if not self.system_info:
            return
        
        if not self.initial_disk_info:
            for disk in self.system_info.disks:
                self.initial_disk_info[disk.device] = disk
        
        total_savings_gb = 0
        if self.scan_results:
            for results in self.scan_results.values():
                total_savings_gb += sum(r.size for r in results) / (1024**3)
        
        for disk in self.system_info.disks:
            disk_frame = ctk.CTkFrame(
                self.disk_content,
                corner_radius=8,
                border_width=1,
                border_color=("#8B9AA8", "#2C3844")
            )
            disk_frame.pack(fill="x", pady=8)
            
            header_frame = ctk.CTkFrame(disk_frame, fg_color="transparent")
            header_frame.pack(fill="x", padx=15, pady=(10, 5))
            
            disk_label = ctk.CTkLabel(
                header_frame,
                text=f"💾 {disk.mountpoint}",
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w"
            )
            disk_label.pack(side="left")
            
            space_label = ctk.CTkLabel(
                header_frame,
                text=f"{disk.total_gb:.1f} GB Gesamt",
                font=ctk.CTkFont(size=11),
                text_color=("gray50", "gray60"),
                anchor="e"
            )
            space_label.pack(side="right")
            
            progress_container = ctk.CTkFrame(disk_frame, fg_color="transparent")
            progress_container.pack(fill="x", padx=15, pady=5)
            
            base_progress = ctk.CTkProgressBar(
                progress_container,
                height=25,
                progress_color=("#4A7BA7", "#2B5A7F")
            )
            base_progress.pack(fill="x")
            base_progress.set(disk.percent_used / 100)
            
            freed_gb = 0
            # FIX: Apply savings ONLY to C: drive (System)
            # In a real scenario, we would map files to drives, but for Phase 1/2
            # Temp/Browser/Log files are 99% on C:
            is_system_drive = "C:" in disk.mountpoint.upper()
            
            if is_system_drive and total_savings_gb > 0:
                freed_gb = total_savings_gb
            
            used_text = f"📊 Belegt: {disk.used_gb:.1f} GB ({disk.percent_used}%)"
            
            if freed_gb > 0:
                new_used_gb = disk.used_gb - freed_gb
                new_percent = (new_used_gb / disk.total_gb * 100) if disk.total_gb > 0 else 0
                
                # VISUALIZATION FIX:
                # 1. Base (Background) = Blue (Original Dirty State)
                # 2. Overlay (Foreground) = Green (New Clean State)
                
                # Base is already Blue (set above). 
                # We just need to ensure the Green bar represents the NEW (smaller) usage.
                
                overlay_progress = ctk.CTkProgressBar(
                    progress_container,
                    height=25,
                    progress_color=("#2fa572", "#1e7350") # Green
                )
                
                # Place overlay on top. 
                # IMPORTANT: CustomTkinter progress bar width is determined by .set()
                # If we place it with relwidth=1, it fills the frame.
                overlay_progress.place(relx=0, rely=0, relwidth=1, relheight=1)
                overlay_progress.set(new_percent / 100)
                
                used_text = f"✓ Bereinigt: {freed_gb:.2f} GB | Neu: {new_used_gb:.1f} GB ({new_percent:.1f}%)"
            
                # To make the "Blue Tip" (Savings) visible:
                # The Base blue bar is behind. The Green bar is on top and shorter.
                # So the difference (Blue stick out) is the trash.
                # User requested: "ohne Reinigung metallisch Blau, mit Reinigung Grün"
                # This achieves exactly that: The 'result' bar is green. The 'old history' is blue behind it.
            
            info_container = ctk.CTkFrame(disk_frame, fg_color="transparent")
            info_container.pack(fill="x", padx=15, pady=(0, 10))
            
            info_label = ctk.CTkLabel(
                info_container,
                text=used_text,
                font=ctk.CTkFont(size=10),
                text_color=("gray30", "gray70"),
                anchor="w"
            )
            info_label.pack(side="left")
            
            free_label = ctk.CTkLabel(
                info_container,
                text=f"💾 Frei: {disk.free_gb:.1f} GB",
                font=ctk.CTkFont(size=10),
                text_color=("gray30", "gray70"),
                anchor="e"
            )
            free_label.pack(side="right")
            
            self.disk_widgets[disk.device] = {
                'frame': disk_frame,
                'base_progress': base_progress,
                'info_label': info_label,
                'free_label': free_label
            }
    
    def start_scan(self):
        """Start scanning cleaners."""
        self.scan_button.configure(state="disabled", text="⏳ Scanne...")
        
        def scan_thread():
            self.scan_results.clear()
            
            for module_name, cleaner in self.cleaners.items():
                self.after(0, self._update_module_status, module_name, "Scanne...")
                
                try:
                    results = cleaner.scan()
                    self.scan_results[module_name] = results
                    
                    total_size = sum(r.size for r in results)
                    size_text = cleaner.format_size(total_size)
                    self.after(
                        0,
                        self._update_module_status,
                        module_name,
                        f"✓ Gefunden: {len(results)} Items ({size_text})"
                    )
                
                except Exception as e:
                    self.scan_results[module_name] = []
                    self.after(0, self._update_module_status, module_name, f"✗ Fehler: {e}")
            
            self.after(0, self._scan_complete)
        
        thread = threading.Thread(target=scan_thread, daemon=True)
        thread.start()
    
    def _update_module_status(self, module_name: str, status: str):
        """Update module status label."""
        cleaner = self.cleaners.get(module_name)
        if cleaner and hasattr(cleaner, 'status_label'):
            cleaner.status_label.configure(text=status)
    
    def _scan_complete(self):
        """Called when scan is complete."""
        self.scan_button.configure(state="normal", text="🔍 SCAN STARTEN")
        
        total_items = sum(len(results) for results in self.scan_results.values())
        if total_items > 0:
            self.clean_button.configure(state="normal")
        
        self._update_disk_overview()
    
    def start_clean(self):
        """Start cleaning (to be implemented)."""
        pass


def main():
    """Entry point for GUI."""
    app = DiskManagerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
