# griglia finta 30x30 incroci (circa 100 m) per provare strade.py e cerca.py
import osmium
w=osmium.SimpleWriter('griglia.osm.pbf')
N=30; nid=1; ids={}
for i in range(N):
  for j in range(N):
    for k in range(3):  # 2 punti intermedi tra un incrocio e l'altro
      ids[(i,j,k)]=nid; w.add_node(osmium.osm.mutable.Node(id=nid, location=(12.0+j*0.0013+k*0.00043, 45.0+i*0.0009))); nid+=1
wid=1
for i in range(N):
  refs=[]
  for j in range(N):
    refs.append(ids[(i,j,0)]);
    if j<N-1: refs+= [ids[(i,j,1)], ids[(i,j,2)]]
  tags={'highway':'residential' if i%5 else 'primary','name':'Via Riga %d'%i}
  if i==7: tags['oneway']='yes'
  if i==10: tags['maxspeed']='50'
  w.add_way(osmium.osm.mutable.Way(id=wid, nodes=refs, tags=tags)); wid+=1
for j in range(N):
  refs=[ids[(i,j,0)] for i in range(N)]
  w.add_way(osmium.osm.mutable.Way(id=wid, nodes=refs, tags={'highway':'secondary' if j%6==0 else 'residential','name':'Via Colonna %d'%j})); wid+=1
# un pezzo isolato che va tolto e una via pedonale che va ignorata
w.add_node(osmium.osm.mutable.Node(id=900001, location=(13.0,46.0))); w.add_node(osmium.osm.mutable.Node(id=900002, location=(13.001,46.0)))
w.add_way(osmium.osm.mutable.Way(id=wid, nodes=[900001,900002], tags={'highway':'residential'})); wid+=1
w.add_way(osmium.osm.mutable.Way(id=wid, nodes=[ids[(0,0,0)],ids[(29,29,0)]], tags={'highway':'footway'})); wid+=1
# luoghi e civici per cerca.py
w.add_node(osmium.osm.mutable.Node(id=950001, location=(12.02,45.013), tags={'place':'town','name':'Borgofinto','population':'12000'}))
w.add_node(osmium.osm.mutable.Node(id=950002, location=(12.001,45.001), tags={'place':'village','name':'Casale'}))
w.add_node(osmium.osm.mutable.Node(id=950003, location=(12.0105,45.0091), tags={'amenity':'pharmacy','name':'Farmacia Centrale'}))
w.add_node(osmium.osm.mutable.Node(id=950004, location=(12.0106,45.0090), tags={'addr:street':'Via Riga 10','addr:housenumber':'12'}))
w.close()
