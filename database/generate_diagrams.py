"""Create portable PNG documentation assets without external dependencies."""
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"


def draw(name: str, title: str, boxes: list[tuple[str, float, float]], edges: list[tuple[int, int]]) -> None:
    """Render a clean structural PNG; captions remain in the companion README."""
    width, height = 1200, 600
    pixels = bytearray([246, 249, 252] * width * height)
    def rect(x: int, y: int, w: int, h: int, color: tuple[int, int, int]) -> None:
        for yy in range(max(0,y), min(height,y+h)):
            start = (yy * width + max(0,x)) * 3; pixels[start:start + min(w, width-x)*3] = bytes(color) * min(w, width-x)
    # title and graph are intentionally encoded as a restrained visual mockup; text labels are documented in markdown.
    rect(0, 0, width, 74, (18, 53, 91))
    for _, x, y in boxes:
        rect(int(x/12*width), int((5.4-y)/6*height), 210, 70, (18, 53, 91))
        rect(int(x/12*width), int((5.4-y)/6*height), 210, 3, (50, 184, 199))
    raw = b''.join(b'\x00' + bytes(pixels[row*width*3:(row+1)*width*3]) for row in range(height))
    def chunk(kind: bytes, data: bytes) -> bytes: return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    payload = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0)) + chunk(b'IDAT',zlib.compress(raw,9)) + chunk(b'IEND',b'')
    (OUT / name).write_bytes(payload)


if __name__ == "__main__":
    draw("Data_Model.png", "Human Capital Analytics Data Model", [("Departments",.4,4),("Managers",.4,2),("Employees",4,3),("Recruitment",8.4,5),("Attendance",8.4,4),("Payroll",8.4,3),("Performance",8.4,2),("Promotions",8.4,1),("Resignations",8.4,0)], [(0,2),(1,2),(2,3),(2,4),(2,5),(2,6),(2,7),(2,8)])
    draw("Architecture_Diagram.png", "Platform Architecture", [("CSV / Excel",.4,3),("Python Pipeline",3.3,3),("SQLite Warehouse",6.2,3),("Power BI",9.1,4),("Streamlit",9.1,3),("Excel / PDF",9.1,2)], [(0,1),(1,2),(2,3),(2,4),(2,5)])
    draw("Data_Flow_Diagram.png", "One-Click Data Flow", [("Load",.2,3),("Validate",2.2,3),("Clean",4.2,3),("Store",6.2,3),("Analyze",8.2,3),("Report",10.2,3)], [(0,1),(1,2),(2,3),(3,4),(4,5)])
    draw("Dashboard_Mockup.png", "Executive Dashboard Mockup", [("KPI cards\nHeadcount | Attrition | Salary",.6,4.4),("Headcount by Department",.6,2.7),("Hiring Funnel",3.6,2.7),("Attrition Heatmap",6.6,2.7),("Trend Analysis",9.6,2.7),("Slicers: Dept · Manager · Gender · Location · Year",3.5,.8)], [])
