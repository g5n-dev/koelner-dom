from book.tech import *
from book.spatial import *
from math import tan,acos,degrees
@draws('buildindex')
def buildindex(p,_):
 p.start(True);p.head('建模工序表')
 p.text(X,123,'从第一块地坪到塔尖','S',36.2,FROST,s=1.1)
 p.lines(X,161,933,'场景 02 依照今天模型的装配关系安排步骤。点击工序名称看累计效果，点击右边的页码看这一组的构造细节。','N',14.7,SOFT,23,limit=2)
 for j in range(2):
    x=X+j*512
    p.line(x,186,x+468,186,BRASS,.79)
    for a,t in [(x,'步骤'),(x+62,'工序'),(x+280,'装配帧'),(x+375,'图解'),(x+432,'细节')]:
        p.text(a,213,t,'NB',12.04,SOFT,s=.55)
    for i,z in enumerate(craft.steps[13*j:13*(j+1)]):
        y=248+i*35.58;n=z['n']
        p.text(x,y,suff(n),'M',14.78,BRASS)
        p.text(x+62,y,z['title'],'NM',14.64,FROST,s=.22,w=211)
        p.text(x+318,y,str(z['frame']),'M',13.47,SOFT,'r')
        p.text(x+375,y,pageof(qn(n)),'M',13.35,p.accent)
        p.text(x+432,y,pageof(tn(n)),'M',13.35,BRASS)
        p.line(x,y+9.8,x+467,y+9.8,DLINE,.52)
        p.go(qn(n),x-2,y-21,410,30)
        p.go(tn(n),x+418,y-21,48,30)
 p.foot(label='查看脚本生成顺序   '+pageof('script'),target='script',extra='场景 02   /   1–1849')
@draws('order')
def order(p,_):
 p.header('怎样跟着模型做一遍','读图方法','同一组几何有三种顺序。切换场景时，先确认当前读的是哪一种。')
 rows=[
 ('01','历史顺序','从旧堂过渡到今天','中世纪从东端开工，旧堂西部一度保留。十九世纪修复旧作，再完成长堂与双塔。选择 01 按年代观看。','h1265','H1265'),
 ('02','装配顺序','从场地向上建模','今日构件分 26 步出现。第 14 步先展示铁架，第 16 步合上高拱，第 17 步铺屋面。该顺序让被遮挡的部分有机会单独出现。','q14','q14'),
 ('PY','程序顺序','在后台构建完整场景','脚本先创建材料、展台和西面构件，再处理殿体、礼仪陈设和历史部分。最后写入显隐与摄影机关键帧，生成其余场景。','!p09','script')]
 for i,(code,title,rub,body,pic,goto)in enumerate(rows):
    x=X+i*334
    p.frame(pic,x,173,312,218,'cover' if not i else 'contain',bg=[None,'#EAE5D9',DEEP][i],goto=goto)
    p.htag(x,424,code,title)
    p.text(x,469,rub,'S',19.6,INK,s=.26)
    p.lines(x,507,308,body,'N',14.15,INK,23.66,limit=5)
    p.chip(goto,x,660,301,['东部初建','高区铁屋架','查看主程序'][i],size=13.58)
 p.foot('H Ri C',label='每组图列明函数及行号。摘录仅供定位，完整可运行脚本见 Koelner_Dom.py。',extra='第 08 章')
def tab(p,n,dark=False):
 c=BRASS if dark else RUST;fg=FROST if dark else INK
 p.start(dark);p.head('第 '+suff(n)+' 步   /   '+('新增几何' if dark else '装配与核对'))
 p.text(X,113,suff(n),'GB',49,c)
 p.line(123,78,123,115,p.rule,.94)
 p.text(146,110,craft.steps[n-1]['title'],'S',31.2,fg,s=.89,w=429)
 x=592;w=438;z=w/26
 for i in range(26):
    p.rect(x+z*i,84,z-3,5.8 if i+1!=n else 12,c if i+1==n else p.accent if i<n else p.rule)
    p.go((tn if dark else qn)(i+1),x+z*i-1,76,z,22)
 value='新增构件   /   保留原空间关系' if dark else '累计效果   /   场景 02'
 p.text(x,115,value,'NM',11.73,p.silver,s=.48)
 p.text(R,115,'第 '+str(craft.steps[n-1]['frame'])+' 帧','NB',12.5,c,'r',s=.2)
@draws('step')
def step(p,r):
    n=r['n'];tab(p,n)
    x=591;w=439
    p.frame('q'+suff(n),X,141,513,513,'contain',goto=tn(n))
    p.frame('m'+suff(n),x,141,w,w*9/16,'contain')
    p.text(x,427,r['why'],'S',20.4,INK,s=.39,w=w)
    p.line(x,445,R,445,RUST,.84)
    y=474
    for i,para in enumerate([r['action'],r['check']]):
        p.text(x,y,'建模' if i==0 else '核对','NB',13.6,[RUST,TEAL][i],s=.36)
        y=p.lines(x+50,y,w-50,para,'N',14.67,INK,23.2,limit=4)+14.6
    assert y-37.8<=636,(p.key,'text',y-37.8)
    p.line(x,642,R,642,THIN,.61)
    start,end=r['first'],r['last']
    period=str(start) if start==end else '%s–%s'%(start,end)
    total=D['assembly'][n-1]['objects']
    # Census in release.json is the newly introduced portion; cumulative count is derived explicitly.
    total=sum(z['nobj'] for z in craft.steps[:n])
    p.text(X,682,'本步新增','NM',12.55,MUTE)
    p.text(X+70,682,f"{r['nobj']:,}",'M',13.4,TEAL)
    p.text(X+142,682,'累计','NM',12.55,MUTE)
    p.text(X+187,682,format(total,','),'M',13.4,TEAL)
    p.text(X+274,682,'就位帧','NM',12.55,MUTE)
    p.text(X+336,682,period,'M',13.4,TEAL)
    p.text(x,682,'镜头场景 09','NM',12.26,MUTE)
    p.text(x+109,682,'第 '+str(r['film'][0])+'–'+str(r['film'][1])+' 帧','NM',12.19,TEAL)
    p.chip(tn(n),x+268,682,171,'本步细节',size=12.5)
    h=hn(r['year']);p.foot(label='对读    '+str(r['year'])+'    /    '+plan[h]['label']+'      '+pageof(h),target=h,extra='新增构件    '+pageof(tn(n)))
    p.go(tn(n),694,716,159,34)
def code_fragment(p,x,y,ln,limit):
    t=source[ln-1].strip()
    p.text(x,y,str(ln),'M',11.74,BRASS)
    groups=re.findall('[ -~]+|[^ -~]+',t)
    fontset=[('M' if s.isascii() else 'NM',s)for s in groups]
    total=sum(width(s,k,12.42) for k,s in fontset)
    size=min(12.42,12.42*(limit-60)/total)
    assert size>=10,(p.key,ln,size)
    xx=x+57
    for k,s in fontset:xx+=p.text(xx,y,s,k,size,FROST)
@draws('pieces')
def pieces(p,r):
    n=r['n'];tab(p,n,True)
    e=direct[n-1];master,aa,bb=pics[n-1]
    x=637;w=393
    p.frame('!p'+suff(n),29,136,584,401,'contain',goto=qn(n))
    p.line(X,548,602,548,DLINE,.65)
    p.text(X,571,'Koelner_Dom.py','M',12.5,BRASS)
    p.text(602,571,'行号与节选    /    省略缩进','NM',12.05,SOFT,'r')
    for j,t in enumerate(e['ln']):code_fragment(p,X,608+26*j,t,551)
    p.line(618,140,618,684,DLINE,.63)
    for i,(suffix,detail)in enumerate(zip('ab',(aa,bb))):
        xx=x+i*204
        p.frame('!p'+suff(n)+suffix,xx,144,189,143,'contain')
        p.text(xx,309,'AB'[i],'M',13.2,BRASS)
        p.text(xx+21,309,e['titles'][i],'NM',12.72,FROST,s=.24,w=169)
    p.line(x,325,R,325,DLINE,.68)
    y=p.stack(x,354,w,[e['a'],e['b']],'SL',14.85,FROST,22.83,11.9,517)
    assert y<544
    p.line(x,530,R,530,DLINE,.63)
    p.text(x,555,'函数入口','NB',12.36,BRASS,s=.57)
    p.text(R,555,'独立网格  '+str(master['nm'])+'    /    本图展开  '+format(master['nf'],',')+' 面','NM',11.95,SOFT,'r')
    for j,(name,ln)in enumerate(zip(r['func'],r['ln'])):
        assert 'def '+name+'(' in source[ln-1],(n,ln,name,source[ln-1])
        p.text(x,584+22.45*j,name+'()','M',12.62,FROST)
        p.text(R,584+22.45*j,str(ln),'M',12.62,BRASS,'r')
    p.foot(label=('等轴图不含摄影地面，少计一件、六面。' if n==1 else '左图为本步新增构件。A、B 两图分别放大，各图比例不同。')+'   /   对照图页   '+pageof(e['k']),target=e['k'],extra='原理解说   '+pageof(mn(e['m'])))
    p.go(mn(e['m']),657,714,194,35)

