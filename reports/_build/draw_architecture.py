"""Report-only principle diagrams traced to the implemented modules."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reports/assets'
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family': 'Arial', 'font.size': 11})
BLUE = '#274e70'

def canvas(size):
    fig, ax = plt.subplots(figsize=size)
    ax.set(xlim=(-2, 102), ylim=(-2, 102))
    ax.axis('off')
    return fig, ax

def box(ax, x, y, w, h, text, color='#eef4f8', fs=11):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.35',
                              linewidth=1.4, edgecolor=BLUE, facecolor=color))
    ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=fs,
            linespacing=1.35, color='#122c42')

def arrow(ax, a, b, label=None, color=BLUE, rad=0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=14,
                                lw=1.4, color=color,
                                connectionstyle=f'arc3,rad={rad}'))
    if label:
        ax.text((a[0]+b[0])/2+1, (a[1]+b[1])/2, label,
                fontsize=9, color=color, va='center')

def save(fig, name):
    fig.savefig(OUT/name, dpi=230, bbox_inches='tight', facecolor='white', pad_inches=.12)
    plt.close(fig)

fig, ax = canvas((9, 8))
box(ax, 23, 88, 54, 10, 'Kho 1.438 ảnh RGB 256 × 256\nMetadata và mã ảnh')
box(ax, 23, 72, 54, 10, 'Đọc ảnh, kiểm tra metadata / hash\nChuẩn bị landmarks và mask theo từng bộ')
arrow(ax, (50,88),(50,82))
for x, title, desc in [(0,'A150','478 → 68 điểm\n136 tọa độ + 14 tỉ lệ'),
                       (26,'B144','Mask da / tóc\nHS + Lab + Hue'),
                       (52,'C1_236','4 ROI v0.4\n4 × 59 bin LBP'),
                       (78,'C2_324','ROI 160 × 192\n9 block Root-HOG')]:
    box(ax,x,48,22,15,title+'\n'+desc,fs=10)
    arrow(ax,(50,72),(x+11,63))
    box(ax,x,29,22,12,{'A150':'Z-score v2','B144':'Hai giai đoạn\nB v2','C1_236':'L1 riêng từng ROI','C2_324':'Root từng block\nL2 toàn vector'}[title],fs=10)
    arrow(ax,(x+11,48),(x+11,41))
    arrow(ax,(x+11,29),(50,21))
box(ax,16,10,68,11,'SQLite: vector float64, trạng thái, version, provenance\nNhập artifact calibration: 20.000 cặp, median bốn bộ',color='#e4f1e9')
box(ax,25,0,50,6,'Gallery + calibration sẵn sàng truy vấn',fs=10)
arrow(ax,(50,10),(50,6))
save(fig,'extraction_architecture.png')

fig, ax = canvas((9, 8))
box(ax,22,88,56,10,'Frontend: HTML / CSS / JavaScript\nChọn ảnh kho hoặc import ảnh ngoài')
box(ax,22,72,56,10,'Backend: ThreadingHTTPServer / PortraitService\nHTTP JSON và tài nguyên ảnh')
arrow(ax,(50,88),(50,82))
box(ax,0,50,44,14,'Ảnh ngoài: upload → crop → xác nhận\nFace detection: đúng một mặt\nExtract A / B / C1 / C2',fs=10)
box(ax,56,50,44,14,'SQLite mở chỉ đọc\nẢnh, vectors, versions, calibration\nSqlFourGallery cache trong RAM',color='#e4f1e9',fs=10)
arrow(ax,(34,72),(22,64));arrow(ax,(66,72),(78,64))
box(ax,0,31,44,12,'Frozen normalization stats\nA150 / B144 / C1_236 / C2_324',fs=10)
box(ax,56,31,44,12,'Ảnh kho: lấy vector theo image_id\nẢnh ngoài: đối chiếu gallery hợp lệ',fs=10)
arrow(ax,(22,50),(22,43));arrow(ax,(78,50),(78,43))
box(ax,17,12,66,13,'Khoảng cách thành phần → chia median + ε\nWeighted fusion → sort (distance, image_id)\nLoại ảnh query / bản sao hash → Top-5',fs=10)
arrow(ax,(22,31),(40,25));arrow(ax,(78,31),(60,25))
box(ax,22,0,56,7,'Frontend hiển thị ảnh, thứ hạng và các khoảng cách',fs=10)
arrow(ax,(50,12),(50,7))
save(fig,'search_architecture.png')

fig, ax = canvas((9, 11))
steps=[(90,'Import PNG / JPEG / WebP\nKiểm tra decoder, MIME, dung lượng'),
       (77,'EXIF transpose → RGB (alpha trên nền trắng)\nCrop vuông theo tọa độ pixel hợp lệ'),
       (64,'Pillow BICUBIC → 256 × 256\nPreview → xác nhận đúng revision'),
       (51,'Face-count gate: đúng một khuôn mặt\nA / C1 / C2: .venv311; B: .venv-uniface'),
       (38,'Trích xuất thật → frozen stats\nKiểm tra đủ bốn vector hữu hạn, đúng chiều'),
       (25,'Load gallery + calibration SQLite (chỉ đọc)\nEuclid A/B/C2; Chi-square C1'),
       (12,'Chia median + ε → weighted fusion\nSort tăng dần, loại trùng hash → Top-5')]
for y,txt in steps:
    box(ax,0,y,72,9,txt,fs=11)
for (y,_),(ny,_) in zip(steps,steps[1:]):arrow(ax,(36,y),(36,ny+9))
errors=[(90,'Sai định dạng /\nquá giới hạn'),(77,'Crop không vuông /\nngoài ảnh'),
        (64,'Chưa xác nhận /\nrevision cũ'),(51,'Không mặt /\nnhiều mặt'),
        (38,'Thiếu vector /\nkhông đủ fusion')]
for y,txt in errors:
    box(ax,78,y,22,9,txt,color='#fbeee9',fs=9)
    arrow(ax,(72,y+4.5),(78,y+4.5),color='#a55b43')
ax.text(36,5,'Nhánh lỗi trả thông báo; không zero-fill hoặc tự hạ xuống fusion thiếu bộ.',
        ha='center',fontsize=9,color='#6e4435')
save(fig,'external_query_flow.png')
print('Saved three architecture diagrams.')
