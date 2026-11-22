#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Native PyQt6 read-only ORBIT11 mission console. No collection/execution UI."""
from __future__ import annotations
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"src"))
from bci_orbit11_agent.viewer import read_report
from bci_orbit11_agent.schema import Hold


def main(argv=None):
    try:
        from PyQt6.QtCore import Qt,QTimer,QRectF,QPointF
        from PyQt6.QtGui import QColor,QPainter,QPen,QRadialGradient,QFont
        from PyQt6.QtWidgets import (QApplication,QWidget,QLabel,QVBoxLayout,QHBoxLayout,
            QListWidget,QPlainTextEdit,QFileDialog,QPushButton,QFrame,QSplitter)
    except ImportError:
        print("HOLD: Install optional PyQt6 in the project GUI venv before launching.",file=sys.stderr)
        return 3

    class OrbitalRadar(QWidget):
        def __init__(self):
            super().__init__()
            self.setMinimumHeight(120)
            self.setMaximumHeight(150)
            self.step=0
            self.timer=QTimer(self)
            self.timer.timeout.connect(self.animate)
            self.timer.start(60)
        def animate(self):
            self.step=(self.step+1)%360
            self.update()
        def paintEvent(self,event):
            painter=QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            w,h=self.width(),self.height()
            origin=QPointF(w*.50,h*.52)
            radius=min(h*.43,60)
            painter.setPen(QPen(QColor(0,229,255,40),1))
            for ratio in (0.8,1.35,1.75):
                painter.drawEllipse(origin,radius*ratio,radius*ratio*.64)
            shade=QRadialGradient(origin-QPointF(radius*.2,radius*.3),radius*1.3)
            shade.setColorAt(0,QColor("#196779"));shade.setColorAt(.68,QColor("#102C3C"))
            shade.setColorAt(1,QColor("#05080D"))
            painter.setBrush(shade)
            painter.setPen(QPen(QColor("#00E5FF"),1))
            painter.drawEllipse(origin,radius*.68,radius*.68)
            # Satellite and tracking line use QPainter's transforms; no external assets.
            painter.save()
            painter.translate(origin)
            painter.rotate(self.step)
            painter.scale(1,.62)
            painter.translate(radius*1.35,0)
            painter.setPen(QPen(QColor("#00E5FF"),2))
            painter.drawLine(-18,0,18,0)
            painter.setBrush(QColor("#650D28"))
            painter.drawRoundedRect(QRectF(-7,-5,14,10),2,2)
            painter.setBrush(QColor("#00E5FF"))
            painter.drawRect(QRectF(-19,-5,9,10))
            painter.drawRect(QRectF(10,-5,9,10))
            painter.restore()
            painter.setPen(QColor("#B9E4F0"))
            painter.drawText(18,26,"ORBIT11   /   MISSION TELEMETRY")
            painter.setPen(QColor("#7CC2D0"))
            painter.drawText(18,h-18,"LOCAL EVIDENCE   •   NO NETWORK/ACTUATION")

    app=QApplication(sys.argv if argv is None else [sys.argv[0],*argv])
    app.setStyleSheet('''
        QWidget { background:#05080D; color:#F4F8FB; font-family:Rajdhani,Arial; font-size:13px; }
        QLabel#title { color:#00E5FF; font-size:26px; font-weight:800; }
        QLabel#subtitle { color:#DABBC7; font-size:12px; }
        QListWidget,QPlainTextEdit { background:#111820; border:1px solid #233F4A;
            border-radius:8px; color:#C9F8FF; padding:9px; font-family:monospace; }
        QListWidget::item:selected {background:#650D28;color:white;}
        QPushButton { background:#650D28; color:#FFFFFF; border:1px solid #00E5FF;
            padding:11px; border-radius:8px; font-weight:700; }
        QPushButton:hover { background:#8C1B43; }
    ''')
    window=QWidget()
    window.setWindowTitle("ORBIT11 / ADAPTIVE INVESTIGATOR / REVIEW ONLY")
    window.resize(1330,820)
    root=QVBoxLayout(window)
    root.addWidget(OrbitalRadar())
    title=QLabel("◉ ORBIT11  //  ADAPTIVE INVESTIGATION")
    title.setObjectName("title");root.addWidget(title)
    subtitle=QLabel("BEACON COMPUTING INITIATIVE  •  CJB-DEV-2026  •  EVIDENCE-ONLY  •  OPERATOR REVIEW")
    subtitle.setObjectName("subtitle");root.addWidget(subtitle)
    bar=QHBoxLayout()
    load=QPushButton("VERIFY + OPEN REPORT")
    status=QLabel("SEALED REPORT REQUIRED  |  NEURAL TRAINING HOLD  |  CONTAINMENT HOLD")
    bar.addWidget(load);bar.addWidget(status,1);root.addLayout(bar)
    split=QSplitter()
    stages=QListWidget();cases=QListWidget();text=QPlainTextEdit()
    text.setReadOnly(True)
    text.setPlainText("Open a report and its .sha256 sidecar. The review console verifies both the file and the internal step-hash chain.")
    stages.setMinimumWidth(350);cases.setMinimumWidth(280)
    split.addWidget(stages);split.addWidget(cases);split.addWidget(text)
    split.setSizes([380,330,620]);root.addWidget(split,1)
    def open_file():
        name,_=QFileDialog.getOpenFileName(window,"Open verified ORBIT11 report","","JSON reports (*.json)")
        if not name:return
        try:
            report=read_report(Path(name))
            stages.clear();cases.clear()
            for s in report["steps"]:
                stages.addItem(f'{s["step"]:02d}  {s["tool"]}  /  {s["status"]}')
            for item in (report.get("triage") or {}).get("reported_cases",[]):
                cases.addItem(f'#{item["case_number"]:02}  {item["profile"]}  /  {item["review_priority"]}')
            text.setPlainText(json.dumps(report,sort_keys=True,indent=2))
            status.setText(f'{report["status"]}  |  AUDIT SHA-256 VERIFIED  |  NO EXECUTION')
        except (Hold,ValueError,TypeError,KeyError,OSError) as exc:
            status.setText("HOLD: " + (str(exc) if isinstance(exc,Hold) else "REPORT_UNAVAILABLE")[:100])
    load.clicked.connect(open_file)
    window.show()
    return app.exec()

if __name__=="__main__":
    raise SystemExit(main())
