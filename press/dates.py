import ast
from edition import BLENDER
tree=ast.parse(BLENDER.read_text(encoding='utf8'))
def data(key):
    for n in tree.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==key:
            return ast.literal_eval(n.value)
    raise ValueError(key)
dates=data('DATES')
assembly=data('BUILD_NAMES')
years=[int(y[0])for y in dates]
def F(t):
    for i,u in enumerate(years):
        if t==u:return i*96+1
        if t<u:return 1+96*(i-1)+round(96*(t-years[i-1])/(u-years[i-1]))
    return len(years)*96+1
