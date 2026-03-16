from PySide6.QtWidgets import QHeaderView, QStyle, QMenu
from PySide6.QtCore import Qt, QRect, Signal, QPoint
from PySide6.QtGui import QPainter, QIcon, QPixmap, QColor
import pandas as pd
from src.core.session import current_session

class DataTypeHeader(QHeaderView):
    """
    Custom Header View that displays a data type icon next to call column name.
    Clicking the icon triggers a type selection menu.
    """
    typeChangeRequested = Signal(int, QPoint) # Col Index, Global Pos
    
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        # Preload icons
        self.icons = {
            "str": QIcon("assets/icons/type_string.svg"),
            "int": QIcon("assets/icons/type_int.svg"),
            "float": QIcon("assets/icons/type_float.svg"),
            "date": QIcon("assets/icons/type_date.svg"),
            "unknown": QIcon("assets/icons/type_string.svg"), # Fallback
            "chevron": QIcon("assets/icons/arrow_down.svg")
        }
        
    def paintSection(self, painter, rect, logicalIndex):
        painter.save()
        
        # 1. Background
        painter.fillRect(rect, QColor("#F8F9F9"))
        
        # Bottom/Right border
        painter.setPen(QColor("#E5E7E9"))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.drawLine(rect.topRight(), rect.bottomRight())
        
        # 2. Determine Data Type Icon
        dtype_icon = self.get_type_icon(logicalIndex)
        
        # 3. Layout: Text | Spacer | [ Icon | v ]
        # Badge Area (Right side)
        badge_width = 46 
        badge_height = 20
        padding = 8
        
        badge_rect = QRect(
            rect.right() - badge_width - padding,
            rect.top() + (rect.height() - badge_height) // 2,
            badge_width,
            badge_height
        )
        
        # Draw Badge Background
        painter.setPen(QColor("#BDC3C7"))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawRoundedRect(badge_rect, 4, 4)
        
        # Draw Type Icon (Left of badge)
        if dtype_icon:
            icon_rect = QRect(badge_rect.left() + 2, badge_rect.top() + 2, 16, 16)
            dtype_icon.paint(painter, icon_rect)
            
        # Draw Chevron (Right of badge)
        chev_rect = QRect(badge_rect.right() - 14, badge_rect.top() + 4, 12, 12)
        self.icons["chevron"].paint(painter, chev_rect)
            
        # Draw Text (Left side)
        text_rect = QRect(
            rect.left() + padding,
            rect.top(),
            rect.width() - badge_width - (padding * 3),
            rect.height()
        )
        
        model = self.model()
        if model:
            text = model.headerData(logicalIndex, self.orientation(), Qt.ItemDataRole.DisplayRole)
            painter.setPen(QColor("#5D6D7E")) # Header Text Color
            painter.setFont(self.font())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, str(text))
            
        painter.restore()
        
    def mousePressEvent(self, event):
        # Check if click is on the badge area
        logicalIndex = self.logicalIndexAt(event.position().toPoint())
        
        if logicalIndex >= 0:
            # Calculate rect for this section
            rect = self.sectionViewportPosition(logicalIndex)
            section_width = self.sectionSize(logicalIndex)
            
            # Badge is on the right
            # Badge width 46 + padding 8 = 54 pixels from right
            click_x_in_section = event.position().x() - rect
            
            if click_x_in_section > (section_width - 60):
                # Clicked on badge area
                self.typeChangeRequested.emit(logicalIndex, event.globalPosition().toPoint())
                return
                
        # Default behavior (Selection)
        super().mousePressEvent(event)

    def get_type_icon(self, col_index):
        # We need access to the DataFrame to know the type
        # This is a bit tricky since proper MVC would pass type via model role
        # For speed/simplicity, we check current_session based on parent context?
        # Better: The model should provide it. But specific DataFrameModel is simple.
        # Let's try to infer from what we know.
        
        # Hack: Check if parent has table_a or table_b
        # Or better, we can inject the DF setter
        
        df = None
        # We need a way to know WHICH dataframe this header belongs to
        # We will set a property on the header instance when creating it
        
        if hasattr(self, "dataframe_ref"):
            df = self.dataframe_ref
            
        if df is not None and col_index < len(df.columns):
            col_name = df.columns[col_index]
            dtype = str(df[col_name].dtype)
            
            if "int" in dtype: return self.icons["int"]
            if "float" in dtype: return self.icons["float"]
            if "datetime" in dtype: return self.icons["date"]
            return self.icons["str"]
            
        return self.icons["unknown"]
