# Minimal MiniYaml (OpenRA) parser/serializer
import copy, re
class Node:
    __slots__=('key','value','children','comment')
    def __init__(s,key,value='',children=None):
        s.key=key; s.value=value; s.children=children if children is not None else []
    def get(s,key):
        for c in s.children:
            if c.key==key: return c
        return None
    def val(s,key,default=None):
        c=s.get(key); return c.value if c else default
    def set(s,key,value=None,children=None):
        c=s.get(key)
        if c is None:
            c=Node(key,value or ''); s.children.append(c)
        if value is not None: c.value=value
        if children is not None: c.children=children
        return c
    def remove(s,key):
        s.children=[c for c in s.children if c.key!=key]
    def remove_prefix(s,prefix):
        s.children=[c for c in s.children if not (c.key==prefix or c.key.startswith(prefix+'@'))]
    def clone(s): return copy.deepcopy(s)
    def __repr__(s): return 'Node(%r,%r,%d)'%(s.key,s.value,len(s.children))

def parse(text):
    root=Node('__root__')
    stack=[(-1,root)]
    for raw in text.split('\n'):
        line=raw.rstrip('\r')
        # strip comments (not inside values with #? OpenRA treats # as comment unless escaped)
        s=line
        i=s.find('#')
        while i!=-1 and i>0 and s[i-1]=='\\': i=s.find('#',i+1)
        if i!=-1: s=s[:i]
        if not s.strip(): continue
        depth=len(s)-len(s.lstrip('\t'))
        body=s.strip()
        if ':' in body:
            k,v=body.split(':',1); k=k.strip(); v=v.strip()
        else:
            k,v=body,''
        n=Node(k,v)
        while stack[-1][0]>=depth: stack.pop()
        stack[-1][1].children.append(n)
        stack.append((depth,n))
    return root

def load(path): return parse(open(path).read())

def dump_nodes(nodes,depth=0,out=None):
    out=out if out is not None else []
    for n in nodes:
        out.append('\t'*depth + n.key + ':' + ((' '+n.value) if n.value!='' else ''))
        dump_nodes(n.children,depth+1,out)
        if depth==0: out.append('')
    return out

def dump(root_or_nodes):
    nodes=root_or_nodes.children if isinstance(root_or_nodes,Node) else root_or_nodes
    return '\n'.join(dump_nodes(nodes)).rstrip('\n')+'\n'
