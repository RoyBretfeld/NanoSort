"""
Collapsible Frame Widget
=========================
A customtkinter frame that can be collapsed/expanded with animation.
"""

import customtkinter as ctk


class CollapsibleFrame(ctk.CTkFrame):
    """
    A frame that can be collapsed and expanded.
    
    Features:
        - Click on header to toggle
        - Smooth animation (optional)
        - Custom colors and styling
    """
    
    def __init__(self, parent, title="Section", fg_color=None, **kwargs):
        """
        Initialize collapsible frame.
        
        Args:
            parent: Parent widget
            title: Section title
            fg_color: Frame color
            **kwargs: Additional CTkFrame arguments
        """
        super().__init__(parent, fg_color=fg_color, **kwargs)
        
        self.title = title
        self.is_collapsed = False
        
        # Header frame (always visible)
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=0, pady=0)
        
        # Toggle button (arrow + title)
        self.toggle_button = ctk.CTkButton(
            self.header_frame,
            text=f"▼ {self.title}",
            command=self.toggle,
            anchor="w",
            fg_color="transparent",
            hover_color=("gray70", "gray30"),
            text_color=("gray10", "gray90"),
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.toggle_button.pack(fill="x", padx=5, pady=5)
        
        # Content frame (collapsible)
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
    def toggle(self):
        """Toggle collapse/expand state."""
        if self.is_collapsed:
            self.expand()
        else:
            self.collapse()
    
    def collapse(self):
        """Collapse the content frame."""
        self.content_frame.pack_forget()
        self.toggle_button.configure(text=f"▶ {self.title}")
        self.is_collapsed = True
    
    def expand(self):
        """Expand the content frame."""
        self.content_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.toggle_button.configure(text=f"▼ {self.title}")
        self.is_collapsed = False
    
    def get_content_frame(self):
        """
        Get the content frame for adding widgets.
        
        Returns:
            The content frame widget
        """
        return self.content_frame
