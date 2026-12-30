"""Navigation between two books, the model, the time series and the vector sheets."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from drawings.project import VIEWS

SOUTH={q['year']:q['key'] for q in VIEWS.values() if q['year']}
assert list(SOUTH)==[1164,1322,1525,1842,1863,1876,1880,1945]

# These are model camera codes, not dates. Each maps to a fixed photographed view.
WALK={
  105:'A9',106:'D2',107:'A6',108:'A2',109:'A2',110:'A5',111:'A1',112:'A9',113:'A4 B9',114:'B8 B1',
  115:'B2 B1',116:'B4 B3',117:'B7 A8',118:'E3 A7',119:'B5 T5',120:'E1 E2',121:'B6',
  122:'D1 D2',123:'C1 C2',124:'C3',125:'T1 T2',126:'T3',127:'T4 T5',128:'F2',129:'F1 F3',
  130:'R01 R02',131:'R03 R04',132:'R05 R06',133:'R07 R08',134:'R09 R10',135:'R11 R12',
  136:'R13 R14',137:'R15 R16',138:'R17 R18',139:'P1 P2',140:'P3 P4',141:'X1 X2',142:'X3 X4',143:'X5',
}
PLATES={
  3:'D1 D2',4:'A9',5:'A2 A3',6:'P2 A8',7:'A7',8:'C1 C2',9:'C3',10:'T1 T2',11:'T3 T4 T5',12:'A4 A5',
  13:'A8 B7',14:'R01 R03 R04 R05 R06',15:'R07 R08 R15',16:'R09 R12 R17',17:'B5 R14',18:'B2',24:'E3 P1',
}
SECTIONS={
  105:'V01',106:'V01',108:'V05',109:'V03',110:'V10',111:'V03',112:'V02',
  119:'V11 V12',120:'V10',122:'V01',123:'V07',124:'V08',125:'V08 V09',126:'V10',127:'V11 V12',
  132:'V13+V14',133:'V15',135:'V16',136:'V15',137:'V15',138:'V16',141:'V07',143:'V08',
}
STEP_SHEETS={
   1:'V01',2:'V01',3:'V01',4:'V01',5:'V04',6:'V05',7:'V07',8:'V09',9:'V03',10:'V08',
   11:'V07',12:'V06',13:'V02',14:'V14',15:'V08',16:'V09',17:'V02',18:'V15+V16',19:'V03',
   20:'V11',21:'V10',22:'V10',23:'V03',24:'V07',25:'V07',26:'V07'
}
def crosslinks(guide,atlas):
    def sheet_link(to,n,key,comparison=False):
        codes=key.split('+')
        if not all(k in VIEWS for k in codes):raise KeyError(key)
        to(n,'drawing#'+key,('对比 · '+key if comparison or len(codes)>1 else '线稿 · '+key+' '+VIEWS[key]['zh']))
    for to,pages in [(guide,WALK),(atlas,PLATES)]:
        for n,keys in pages.items():
            for k in keys.split():to(n,'guide#view/'+k,'3D · '+k)
    for n,keys in SECTIONS.items():
        for k in keys.split():sheet_link(guide,n,k)
    for k,view in VIEWS.items():
        n=view['page']
        sheet_link(atlas,n,k)
        if view['year']:atlas(n,'guide#year/'+str(view['year']),'3D · '+str(view['year']))
    for n,pair in [(14,'V13+V14'),(20,'V17+V18'),(21,'V18+V19'),(22,'V20+V23'),(23,'V23+V24')]:
        sheet_link(atlas,n,pair,True)
    guide(115,'figures#F05-body','柱像 · 彼得')
    guide(195,'figures#F06-body','柱像 · 基督')

