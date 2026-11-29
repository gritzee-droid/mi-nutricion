from pathlib import Path
import struct,zlib,math
root=Path(__file__).resolve().parent
src=["17,35 12,39 8,46 6,53 5,61 6,69 9,77 14,86 18,92 22,96 27,100 30,101 34,102 40,102 46,99 49,99 55,102 60,102 64,101 70,97 76,92 81,84 85,74 88,65 88,57 87,51 85,44 81,39 78,36 74,33 68,31 63,30 59,30 54,31 52,32 47,36 41,31 34,30 29,30 24,31","61,35 63,35 64,36 64,38 66,37 70,37 72,38 75,41 76,43 76,45 75,48 76,49 78,47 79,47 80,48 81,50 81,51 80,53 83,55 84,57 84,60 83,62 81,64 79,64 77,63 76,64 77,65 80,66 81,67 82,70 82,72 80,74 79,76 76,77 74,76 73,76 74,78 76,78 77,80 77,81 76,83 73,84 71,82 69,82 72,85 72,88 71,90 69,92 67,93 64,93 62,92 59,88 57,87 55,87 53,88 54,90 55,89 58,89 61,93 61,96 59,97 58,98 55,96 56,94 54,95 52,95 50,94 49,91 49,87 50,85 52,83 56,83 56,81 52,81 50,80 49,77 49,74 50,72 52,70 58,70 60,69 62,68 62,66 62,64 60,64 61,67 60,68 57,69 53,68 51,67 49,64 49,60 51,58 54,56 54,55 51,55 49,53 49,50 50,48 51,46 53,46 57,46 56,45 55,44 50,45 50,42 51,39 56,36","74,68 71,68 67,70 66,72 68,75 68,76 66,78 63,78 61,76 62,74 59,75 55,75 54,76 55,76 58,77 60,78 62,81 60,84 63,84 64,84 66,86 66,89 67,88 67,86 66,84 63,82 63,80 67,79 69,78 69,76 68,73 68,72 70,69 73,69 74,70 76,71 76,73 77,73 77,72 76,70","79,58 77,57 74,53 71,51 70,48 68,46 67,47 69,48 69,50 68,51 64,52 62,53 57,50 54,50 54,51 56,52 59,53 61,56 60,58 57,58 55,60 54,63 55,64 56,64 55,63 56,61 59,60 61,60 64,61 66,63 67,66 68,65 68,64 69,64 71,62 72,60 70,58 69,58 70,59 70,61 68,62 66,62 63,58 63,56 63,55 66,53 69,53 72,54 74,56 76,58 77,58 78,59","56,40 58,41 60,43 62,45 62,48 63,47 63,45 65,43 68,42 71,43 71,42 69,41 66,41 63,42 59,40 56,39","70,14 67,14 63,14 56,18 52,24 50,31 53,29 61,27 65,25 68,20","59,5 58,5 56,6 52,12 49,21 49,28 50,24 53,17 57,12 61,8 60,6","22,4 22,10 23,15 24,19 27,22 29,25 33,27 42,30 47,32 48,26 47,19 46,15 43,10 38,6 34,5 29,4"]
paths=[[tuple(map(float,p.split(','))) for p in line.split()] for line in src]
def mirror(path): return [(94-x,y) for x,y in path]
contours=[(paths[0],True),(paths[1],False),(mirror(paths[1]),False)]
for p in paths[2:5]: contours.extend([(p,True),(mirror(p),True)])
contours.extend((p,True) for p in paths[5:])
def mid(a,b):return ((a[0]+b[0])/2,(a[1]+b[1])/2)
def pair(p):return ' '.join(str(round(v,3)) for v in p)
def d(path):
    start=mid(path[-1],path[0])
    return 'M '+pair(start)+' '+' '.join('Q '+pair(p)+' '+pair(mid(p,path[(i+1)%len(path)])) for i,p in enumerate(path))+' Z'
svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-12 -6 118 118" role="img" aria-label="Manzana con cerebro"><defs><linearGradient id="blue" x1="0" x2="0.7" y1="0" y2="1"><stop stop-color="#0878DB"/><stop offset="1" stop-color="#07449A"/></linearGradient></defs>'+''.join('<path d="'+d(p)+'" fill="'+('url(#blue)' if blue else '#ffffff')+'"/>' for p,blue in contours)+'</svg>'
(root/'logo.svg').write_text(svg,encoding='utf-8')
def sampled(p):
    out=[]
    for i,b in enumerate(p):
        a=mid(p[i-1],b);c=mid(b,p[(i+1)%len(p)])
        for j in range(6):
            t=j/6;out.append(((1-t)**2*a[0]+2*t*(1-t)*b[0]+t*t*c[0],(1-t)**2*a[1]+2*t*(1-t)*b[1]+t*t*c[1]))
    return out
def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
def icon(n):
    N=n*2
    rows=[bytearray([255]*(N*3)) for _ in range(N)]
    for path,blue in contours:
        poly=[((x-47)*N/151+N/2,(y-53)*N/151+N/2) for x,y in sampled(path)]
        edges=list(zip(poly,poly[1:]+poly[:1]))
        for iy in range(max(0,math.floor(min(y for x,y in poly))),min(N,math.ceil(max(y for x,y in poly)))):
            y=iy+.5
            hits=sorted(x1+(y-y1)*(x2-x1)/(y2-y1) for (x1,y1),(x2,y2) in edges if min(y1,y2)<=y<max(y1,y2))
            color=bytes((8, max(65,int(120-55*y/N)),max(148,int(220-70*y/N)))) if blue else b'\xff\xff\xff'
            for l,r in zip(hits[::2],hits[1::2]):
                a=max(0,math.ceil(l-.5));b=min(N,math.ceil(r-.5))
                if b>a:rows[iy][a*3:b*3]=color*(b-a)
    out=[]
    for y in range(n):
        row=bytearray()
        for x in range(n):
            for c in range(3):row.append(sum(rows[y*2+dy][(x*2+dx)*3+c] for dy in (0,1) for dx in (0,1))//4)
        out.append(b'\x00'+row)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(out),9))+chunk(b'IEND',b'')
    (root/f'icon-{n}-v7.png').write_bytes(png)
    (root/f'icon-{n}.png').write_bytes(png)
for n in (192,512):icon(n)
print('Logo vectorial e iconos generados')

# Independent clinician generator icon: blue tile with a white key and code lines.
def generator_icon(n):
    N=n*2
    rows=[]
    for iy in range(N):
        y=(iy+.5)/N
        row=bytearray()
        for ix in range(N):
            x=(ix+.5)/N
            bg=(16, int(103-30*y), int(192-22*y))
            white=(255,255,255)
            ring=((x-.40)**2+(y-.39)**2)**.5
            key=(.135<=ring<=.205) or (.48<=x<=.78 and abs(y-(x-.09))<.038) or (.64<=x<=.71 and .56<=y<=.71) or (.73<=x<=.80 and .65<=y<=.78)
            line=(.22<=x<=.46 and .72<=y<=.76) or (.22<=x<=.40 and .81<=y<=.85)
            row.extend(white if key or line else bg)
        rows.append(row)
    raw=[]
    for y in range(n):
        row=bytearray()
        for x in range(n):
            for c in range(3):row.append(sum(rows[2*y+dy][(2*x+dx)*3+c] for dy in (0,1) for dx in (0,1))//4)
        raw.append(b'\x00'+row)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(raw),9))+chunk(b'IEND',b'')
    (root/'generador').mkdir(exist_ok=True)
    (root/'generador'/f'icon-{n}.png').write_bytes(png)
for n in (192,512):generator_icon(n)

# Bundle OCR resources at build time. Images are processed in the browser.
from urllib.request import urlopen, Request
from concurrent.futures import ThreadPoolExecutor
ocr_dir=root/'generador'/'ocr'
ocr_dir.mkdir(parents=True,exist_ok=True)
ocr_sources={
'tesseract.min.js':'https://cdn.jsdelivr.net/npm/tesseract.js@5.0.0/dist/tesseract.min.js',
'worker.min.js':'https://cdn.jsdelivr.net/npm/tesseract.js@5.0.0/dist/worker.min.js',
'tesseract-core-lstm.wasm.js':'https://cdn.jsdelivr.net/npm/tesseract.js-core@5.0.0/tesseract-core-lstm.wasm.js',
'spa.traineddata.gz':'https://cdn.jsdelivr.net/npm/@tesseract.js-data/spa@1.0.0/4.0.0_best_int/spa.traineddata.gz'
}
def get_ocr(item):
    name,url=item
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=18) as response:
            data=response.read()
        if len(data)<1000:raise ValueError('incomplete dependency')
        (ocr_dir/name).write_bytes(data)
        print('OCR asset',name,len(data))
    except Exception as exc:
        print('Optional OCR asset unavailable:',name,str(exc))
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(get_ocr,ocr_sources.items()))
