import sys
import os
import sqlite3
import base64
from datetime import datetime

from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QListWidget, 
                             QListWidgetItem, QLabel, QHBoxLayout, QPushButton, 
                             QGraphicsDropShadowEffect, QFrame, QAbstractItemView, QLineEdit)
from PyQt6.QtCore import Qt, QObject, pyqtSignal, QByteArray, QBuffer, QIODevice, QSize, QTimer, QPropertyAnimation, QUrl
from PyQt6.QtGui import QClipboard, QImage, QPixmap, QIcon, QColor, QFont, QCursor

from pynput import keyboard

DB_PATH = os.path.join(os.path.dirname(__file__), "history.db")
MAX_ITEMS = 30

STYLESHEET = """
QWidget {
    font-family: 'Segoe UI', 'Inter', 'Roboto', sans-serif;
    color: #cdd6f4;
}
#MainFrame {
    background-color: #11111b;
    border-radius: 16px;
    border: 1px solid #313244;
}
QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}
QListWidget::item {
    background-color: #1e1e2e;
    border-radius: 12px;
    margin: 5px 12px;
    border: 1px solid #313244;
}
QListWidget::item:hover {
    background-color: #313244;
    border: 1px solid #b4befe;
}
QListWidget::item:selected {
    background-color: #45475a;
    border: 1px solid #cba6f7;
}

/* Elegant Scrollbar */
QScrollBar:vertical {
    border: none;
    background: #11111b;
    width: 8px;
    border-radius: 4px;
    margin: 0px 2px 0px 0px;
}
QScrollBar::handle:vertical {
    background: #45475a;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #585b70;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}

/* Search Bar */
QLineEdit#SearchBar {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 10px 15px;
    font-size: 14px;
    color: #cdd6f4;
    margin: 0px 12px 10px 12px;
}
QLineEdit#SearchBar:focus {
    border: 1px solid #cba6f7;
    background-color: #1e1e2e;
}

QLabel#Title {
    font-size: 20px;
    font-weight: 800;
    color: #cba6f7;
    padding: 15px 12px 5px 12px;
    letter-spacing: 1px;
}
"""

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clipboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT,
            type TEXT,
            pinned INTEGER DEFAULT 0,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

class Database:
    @staticmethod
    def add_item(content, item_type):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM clipboard WHERE content=? AND type=?", (content, item_type))
        existing = cursor.fetchone()
        if existing:
            cursor.execute("UPDATE clipboard SET timestamp=CURRENT_TIMESTAMP WHERE id=?", (existing[0],))
        else:
            cursor.execute("INSERT INTO clipboard (content, type) VALUES (?, ?)", (content, item_type))
            
        cursor.execute("SELECT id FROM clipboard WHERE pinned=0 ORDER BY timestamp DESC LIMIT -1 OFFSET ?", (MAX_ITEMS,))
        old_items = cursor.fetchall()
        for item in old_items:
            cursor.execute("DELETE FROM clipboard WHERE id=?", (item[0],))
            
        conn.commit()
        conn.close()

    @staticmethod
    def get_items(search_query=""):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        if search_query:
            query = f"%{search_query}%"
            cursor.execute("SELECT id, content, type, pinned, timestamp FROM clipboard WHERE type='text' AND content LIKE ? ORDER BY pinned DESC, timestamp DESC", (query,))
        else:
            cursor.execute("SELECT id, content, type, pinned, timestamp FROM clipboard ORDER BY pinned DESC, timestamp DESC")
        items = cursor.fetchall()
        conn.close()
        return items

    @staticmethod
    def toggle_pin(item_id, current_pin_status):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        new_status = 1 if current_pin_status == 0 else 0
        cursor.execute("UPDATE clipboard SET pinned=? WHERE id=?", (new_status, item_id))
        conn.commit()
        conn.close()

def format_timestamp(ts_string):
    try:
        dt = datetime.strptime(ts_string, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%I:%M %p")
    except:
        return ""

class ClipboardItemWidget(QWidget):
    def __init__(self, item_id, content, item_type, pinned, timestamp, parent_list, on_pin_toggle):
        super().__init__()
        self.item_id = item_id
        self.content = content
        self.item_type = item_type
        self.pinned = pinned
        self.on_pin_toggle = on_pin_toggle
        
        layout = QHBoxLayout()
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(15)
        
        # Content Section
        content_layout = QVBoxLayout()
        content_layout.setSpacing(4)
        
        if item_type == "text":
            display_text = content.replace('\n', ' ↵ ')
            display_text = display_text[:90] + ("..." if len(display_text) > 90 else "")
            self.label = QLabel(display_text)
            self.label.setStyleSheet("font-size: 14px; font-weight: 500; color: #cdd6f4;")
            content_layout.addWidget(self.label)
        else:
            img_data = base64.b64decode(content)
            pixmap = QPixmap()
            pixmap.loadFromData(img_data)
            self.label = QLabel()
            self.label.setPixmap(pixmap.scaled(120, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            self.label.setStyleSheet("border-radius: 6px; border: 1px solid #45475a;")
            content_layout.addWidget(self.label)
            
        # Timestamp
        time_str = format_timestamp(timestamp)
        time_label = QLabel(time_str)
        time_label.setStyleSheet("font-size: 11px; color: #6c7086; font-weight: bold;")
        content_layout.addWidget(time_label)
        
        layout.addLayout(content_layout, stretch=1)
            
        # Pin Button
        self.pin_btn = QPushButton("★" if pinned else "☆")
        self.pin_btn.setFixedSize(36, 36)
        self.pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        if pinned:
            self.pin_btn.setStyleSheet("background-color: #f9e2af; color: #11111b; font-size: 20px; border-radius: 18px;")
        else:
            self.pin_btn.setStyleSheet("background-color: transparent; border: 2px solid #585b70; color: #585b70; font-size: 20px; border-radius: 18px;")
        
        self.pin_btn.clicked.connect(self.toggle_pin)
        layout.addWidget(self.pin_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
        
        self.setLayout(layout)
        
    def toggle_pin(self):
        Database.toggle_pin(self.item_id, self.pinned)
        self.on_pin_toggle()

class HotkeySignaler(QObject):
    show_window_signal = pyqtSignal()

class ClipboardManagerUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Clipboard Manager")
        self.resize(420, 600)
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Popup)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("MainFrame")
        
        # Premium Drop Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 180))
        shadow.setOffset(0, 8)
        self.main_frame.setGraphicsEffect(shadow)
        
        frame_layout = QVBoxLayout(self.main_frame)
        frame_layout.setContentsMargins(0, 0, 0, 15)
        frame_layout.setSpacing(5)
        
        title = QLabel("Clipboard")
        title.setObjectName("Title")
        frame_layout.addWidget(title)
        
        # Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setObjectName("SearchBar")
        self.search_bar.setPlaceholderText("Search history...")
        self.search_bar.textChanged.connect(self.on_search)
        frame_layout.addWidget(self.search_bar)
        
        self.list_widget = QListWidget()
        self.list_widget.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        frame_layout.addWidget(self.list_widget)
        
        main_layout.addWidget(self.main_frame)
        
        self.clipboard = QApplication.clipboard()
        self.clipboard.dataChanged.connect(self.on_clipboard_change)
        
        self.internal_change = False
        self.setStyleSheet(STYLESHEET)
        
        self.refresh_list()
        
        # Setup Fade Animation
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(200)
        
        self.drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()
            
    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        event.accept()

    def on_clipboard_change(self):
        if self.internal_change:
            self.internal_change = False
            return
            
        mime_data = self.clipboard.mimeData()
        
        if mime_data.hasImage():
            image = self.clipboard.image()
            if not image.isNull():
                ba = QByteArray()
                buffer = QBuffer(ba)
                buffer.open(QIODevice.OpenModeFlag.WriteOnly)
                image.save(buffer, "PNG")
                b64 = base64.b64encode(ba.data()).decode('utf-8')
                Database.add_item(b64, "image")
                self.refresh_list()
        elif mime_data.hasText():
            text = mime_data.text()
            if text.strip():
                Database.add_item(text, "text")
                self.refresh_list()

    def on_search(self, text):
        self.refresh_list(text)

    def refresh_list(self, search_query=""):
        self.list_widget.clear()
        items = Database.get_items(search_query)
        for item in items:
            item_id, content, item_type, pinned, timestamp = item
            
            list_item = QListWidgetItem(self.list_widget)
            widget = ClipboardItemWidget(item_id, content, item_type, pinned, timestamp, self.list_widget, lambda: self.refresh_list(self.search_bar.text()))
            list_item.setSizeHint(widget.sizeHint())
            
            list_item.setData(Qt.ItemDataRole.UserRole, (content, item_type))
            
            self.list_widget.addItem(list_item)
            self.list_widget.setItemWidget(list_item, widget)

    def on_item_clicked(self, item):
        content, item_type = item.data(Qt.ItemDataRole.UserRole)
        
        self.internal_change = True
        if item_type == "text":
            self.clipboard.setText(content)
        elif item_type == "image":
            img_data = base64.b64decode(content)
            img = QImage()
            img.loadFromData(img_data)
            self.clipboard.setImage(img)
            
        self.hide()
        QTimer.singleShot(100, self._simulate_paste)

    def _simulate_paste(self):
        from pynput.keyboard import Controller, Key
        keyboard_controller = Controller()
        with keyboard_controller.pressed(Key.ctrl):
            keyboard_controller.press('v')
            keyboard_controller.release('v')

    def toggle_visibility(self):
        if self.isVisible():
            self.animation.setStartValue(1.0)
            self.animation.setEndValue(0.0)
            self.animation.finished.connect(self.hide_and_disconnect)
            self.animation.start()
        else:
            self.search_bar.clear()
            self.refresh_list()
            
            cursor_pos = QCursor.pos()
            screen = QApplication.primaryScreen().geometry()
            
            x = cursor_pos.x() - self.width() // 2
            y = cursor_pos.y() - 20
            
            if x < 0: x = 0
            if x + self.width() > screen.width(): x = screen.width() - self.width()
            if y < 0: y = 0
            if y + self.height() > screen.height(): y = screen.height() - self.height()
                
            self.move(x, y)
            
            self.setWindowOpacity(0.0)
            self.show()
            self.activateWindow()
            self.raise_()
            
            try:
                self.animation.finished.disconnect(self.hide_and_disconnect)
            except:
                pass
                
            self.animation.setStartValue(0.0)
            self.animation.setEndValue(1.0)
            self.animation.start()
            
            self.search_bar.setFocus()
            
    def hide_and_disconnect(self):
        self.hide()
        try:
            self.animation.finished.disconnect(self.hide_and_disconnect)
        except:
            pass

def main():
    init_db()
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    signaler = HotkeySignaler()
    ui = ClipboardManagerUI()
    
    signaler.show_window_signal.connect(ui.toggle_visibility)
    
    def on_activate_h():
        signaler.show_window_signal.emit()

    hotkey = keyboard.HotKey(
        keyboard.HotKey.parse('<cmd>+v'),
        on_activate_h)

    def on_press(k):
        hotkey.press(l.canonical(k))

    def on_release(k):
        hotkey.release(l.canonical(k))
        
    l = keyboard.Listener(on_press=on_press, on_release=on_release)
    l.start()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
