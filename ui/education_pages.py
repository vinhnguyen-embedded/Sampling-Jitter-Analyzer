"""Static, Vietnamese-first introductory pages."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout

from ui.widgets import label, scroll

ART = Path(__file__).resolve().parents[1] / "assets" / "education"

STYLE = """
QFrame#article { background: #faf1e7; }
QFrame#articleSection { background: transparent; }
QFrame#heroBand { background: #f6e9da; }
QFrame#articleBand { background: #f4e6d6; border-radius: 16px; }
QFrame#article QLabel { color: #263338; }
QFrame#article QLabel[role="hero"] { color: #10353d; font-size: 28px; }
QFrame#article QLabel[role="title"] { color: #10353d; font-size: 26px; }
QFrame#article QLabel[role="section"] { color: #10353d; font-size: 20px; }
QFrame#article QLabel[role="subheading"] { color: #10353d; font-size: 16px; font-weight: 500; }
QFrame#article QLabel[role="featureIcon"] { color: #a75b13; font-size: 25px; }
QFrame#article QLabel[role="caption"] { color: #5b4836; font-size: 12px; }
QFrame#article QLabel[role="kicker"] { color: #634720; font-weight: 500; }
QFrame#article QLabel[role="attribute"] {
    color: #243338; background: #fbf0e2; border: 1px solid #eddbc6;
    border-radius: 16px; padding: 9px 14px;
}
QFrame#articleRule { background: #d58b2a; border-radius: 2px; }
QFrame#article QPushButton { background: #153a43; color: #fff8ee; padding: 5px 16px; }
QFrame#article QPushButton#feature {
    background: #f7eadb; color: #10353d; border: 1px solid #f0e1d0;
    border-radius: 14px; min-height: 72px; text-align: left; padding: 4px 18px;
}
QFrame#article QPushButton#feature:hover, QFrame#article QPushButton#feature:focus {
    background: #f0dfca; border-color: #a37039;
}
"""


def block(name="articleSection", margins=(0, 0, 0, 0), horizontal=False):
    frame = QFrame()
    frame.setObjectName(name)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(12)
    return frame, layout


def artwork(name, width, height, description):
    image = label()
    image.setFixedSize(width, height)
    image.setAlignment(Qt.AlignmentFlag.AlignCenter)
    pixmap = QPixmap(str(ART / f"{name}.png"))
    ratio = image.devicePixelRatioF()
    pixmap = pixmap.scaled(round(width * ratio), round(height * ratio),
                          Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    pixmap.setDevicePixelRatio(ratio)
    image.setPixmap(pixmap)
    image.setAccessibleName(description)
    return image


def heading(layout, title):
    layout.addWidget(label(title, "section", True))
    rule = QFrame()
    rule.setObjectName("articleRule")
    rule.setFixedSize(46, 4)
    layout.addWidget(rule)


def article():
    body, layout = block("article")
    body.setStyleSheet(STYLE)
    layout.setSpacing(0)
    return scroll(body), layout


FEATURES = (
    ("Khám phá jitter", "Tìm hiểu cách sai lệch thời điểm lấy mẫu tạo ra sai số biên độ.", "sampling"),
    ("Phân tích sin", "Mô phỏng tín hiệu sin, quan sát sai số, phổ và SNR theo độ lệch chuẩn.", "spectrum"),
    ("Âm thanh", "Nghe so sánh A/B và phân tích ảnh hưởng của jitter lên tín hiệu âm thanh.", "audio"),
)


def article_button(text, command):
    action = QPushButton(text)
    action.setCursor(Qt.CursorShape.PointingHandCursor)
    action.clicked.connect(command)
    return action


def overview(navigate, about, logo):
    page, root = article()
    hero, row = block("heroBand", (40, 20, 24, 20), horizontal=True)
    intro, copy = block()
    copy.setSpacing(8)
    title_row = QHBoxLayout()
    title_row.setSpacing(16)
    accent = QFrame()
    accent.setObjectName("articleRule")
    accent.setFixedSize(4, 49)
    title_row.addWidget(accent)
    title = QVBoxLayout()
    title.setSpacing(3)
    title.addWidget(label("GIỚI THIỆU ỨNG DỤNG", "kicker"))
    title.addWidget(label("Sampling Jitter Analyzer", "hero", True))
    title_row.addLayout(title, 1)
    copy.addStretch()
    copy.addLayout(title_row)
    copy.addWidget(label("Ứng dụng mô phỏng và phân tích ảnh hưởng của sampling jitter lên tín hiệu số, "
                         "giúp trực quan hóa hiện tượng và đánh giá mức suy giảm chất lượng tín hiệu.", wrap=True))
    attributes = QHBoxLayout()
    for text in ("∿  Trực quan", "◇  Dễ hiểu", "✓  Hỗ trợ học tập"):
        attributes.addWidget(label(text, "attribute"))
    attributes.addStretch()
    copy.addSpacing(8)
    copy.addLayout(attributes)
    copy.addStretch()
    row.addWidget(intro, 1)
    row.addWidget(artwork("laptop", 406, 243, "Máy tính hiển thị đường sin và các mẫu"))
    root.addWidget(hero)

    content, layout = block(margins=(32, 24, 32, 28))
    layout.setSpacing(20)
    explain, row = block(horizontal=True)
    prose, copy = block()
    heading(copy, "Sampling Jitter là gì?")
    copy.addWidget(label("Sampling jitter là sự sai lệch của thời điểm lấy mẫu so với thời điểm lý tưởng. "
                         "Sai lệch này có thể làm thay đổi biên độ mẫu và làm giảm SNR, đặc biệt với tín hiệu tần số cao.",
                         wrap=True))
    copy.addStretch()
    figure, fig = block()
    fig.addWidget(artwork("timing", 400, 172, "Mẫu danh định màu xanh và mẫu thực màu cam cùng nằm trên một đường sin"))
    fig.addWidget(label("Độ lệch thời gian được phóng đại để minh họa.", "caption"))
    row.addWidget(prose, 1)
    row.addWidget(figure)
    layout.addWidget(explain)

    objectives, row = block("articleBand", (20, 14, 24, 14), horizontal=True)
    row.addWidget(artwork("objectives", 236, 106, "Minh họa cửa sổ phân tích tín hiệu"))
    prose, copy = block()
    copy.addWidget(label("Ứng dụng này giúp bạn làm gì?", "section", True))
    for text in ("Hiểu bản chất của sampling jitter.",
                 "Phân tích ảnh hưởng của jitter lên tín hiệu sin.",
                 "Đánh giá tác động của jitter đối với tín hiệu âm thanh."):
        copy.addWidget(label("✓  " + text, wrap=True))
    row.addWidget(prose, 1)
    layout.addWidget(objectives)

    features, entries = block()
    heading(entries, "Các chức năng chính")
    for index, (title, description, asset) in enumerate(FEATURES, 1):
        action = article_button("", lambda _checked=False, target=index: navigate(target))
        action.setObjectName("feature")
        action.setAccessibleName(title)
        action.setAccessibleDescription(description)
        action.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row = QHBoxLayout(action)
        row.setContentsMargins(18, 8, 18, 8)
        marker = label(("◈", "▥", "♫")[index - 1], "featureIcon")
        marker.setFixedWidth(35)
        row.addWidget(marker)
        copy = QVBoxLayout()
        copy.setSpacing(4)
        copy.addWidget(label(title, "subheading"))
        copy.addWidget(label(description, wrap=True))
        row.addLayout(copy, 1)
        row.addWidget(artwork(asset, 160, 56, "Minh họa chức năng"))
        row.addSpacing(14)
        row.addWidget(label("›", "featureIcon"))
        for child in action.findChildren(QFrame):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        entries.addWidget(action)
    layout.addWidget(features)

    cta, row = block("articleBand", (20, 16, 24, 16), horizontal=True)
    row.addWidget(artwork("journey", 270, 120, "Đường mòn dẫn đến lá cờ"))
    prose, copy = block()
    copy.addWidget(label("Bắt đầu khám phá", "section"))
    copy.addWidget(label("Theo dõi từng bước từ thời điểm lấy mẫu đến sai số trên tín hiệu.", wrap=True))
    copy.addWidget(article_button("Khám phá jitter →", lambda: navigate(1)), alignment=Qt.AlignmentFlag.AlignLeft)
    row.addWidget(prose, 1)
    layout.addWidget(cta)
    identity = QHBoxLayout()
    identity.addWidget(logo)
    identity.addWidget(label("Trường Đại học Bách khoa · Nhóm 06", "caption"))
    identity.addStretch()
    identity.addWidget(article_button("Thông tin nhóm", about))
    layout.addLayout(identity)
    root.addWidget(content)
    return page


LESSONS = (
    ("Lấy mẫu tín hiệu là gì?",
     "Tín hiệu liên tục có giá trị tại mọi thời điểm. Bộ lấy mẫu ghi lại biên độ sau mỗi chu kỳ Tₛ "
     "để tạo một dãy số. Các chấm xanh đánh dấu các thời điểm cách đều nhau.",
     "nominal", "Khoảng cách giữa hai thời điểm danh định là Tₛ."),
    ("Sampling jitter là gì?",
     "Đồng hồ lấy mẫu có thể kích sớm hoặc muộn. Độ lệch Δt là khoảng cách có dấu giữa thời điểm "
     "thực và thời điểm danh định của cùng một mẫu.",
     "timing", "Xanh · mẫu danh định. Cam · mẫu thực. Độ lệch thời gian được phóng đại."),
    ("Từ sai lệch thời gian đến sai số biên độ",
     "Vì phép đo diễn ra ở thời điểm khác, nó đọc giá trị khác trên cùng một đường tín hiệu. "
     "Sai số e bằng biên độ thực trừ biên độ danh định.",
     "error", "Δt theo chiều ngang, e theo chiều dọc. Độ lệch thời gian được phóng đại."),
    ("Vì sao độ dốc và tần số quan trọng?",
     "Cùng một Δt, đoạn dốc tạo sai số lớn hơn vùng gần đỉnh. Với sóng sin cùng biên độ, "
     "tần số cao hơn cho độ dốc cực đại lớn hơn.",
     "slope", "Hai vị trí có cùng Δt được phóng đại. Sai số biên độ khác nhau."),
    ("Jitter ảnh hưởng thế nào đến SNR?",
     "SNR so sánh công suất tín hiệu gốc với công suất sai số. Khi sai số tăng với cùng tín hiệu gốc, "
     "SNR giảm. Ở miền jitter nhỏ, tăng độ lệch chuẩn thời gian thường làm SNR của sóng sin giảm.",
     None, None),
)


def explorer(navigate):
    page, root = article()
    content, layout = block(margins=(48, 32, 48, 40))
    layout.setSpacing(24)
    intro, copy = block()
    copy.addWidget(label("Khám phá jitter", "title"))
    copy.addWidget(label("Từ một nhịp lấy mẫu bị lệch đến sai số trên tín hiệu số.", wrap=True))
    layout.addWidget(intro)
    for title, text, asset, caption in LESSONS:
        section, copy = block()
        heading(copy, title)
        copy.addWidget(label(text, wrap=True))
        if asset:
            copy.addWidget(artwork(asset, 560, 236, caption), alignment=Qt.AlignmentFlag.AlignHCenter)
            note = label(caption, "caption", True)
            note.setAlignment(Qt.AlignmentFlag.AlignCenter)
            copy.addWidget(note)
        layout.addWidget(section)
    actions = QHBoxLayout()
    actions.addWidget(article_button("Phân tích sin →", lambda: navigate(2)))
    actions.addWidget(article_button("Phân tích âm thanh →", lambda: navigate(3)))
    actions.addStretch()
    layout.addLayout(actions)
    root.addWidget(content)
    return page
