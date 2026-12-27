"""Check unchanged camera offers and deliberate changes to the printed contract."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
OPENING=HERE.parent/"first-visible-offer/opening"


def read(helpers, kit, later, candidate_dir):
    sys.path[:0]=[str(candidate_dir),str(helpers),str(kit)]
    import agent
    visits=json.loads((OPENING/"site-visits.json").read_bytes())["visits"]
    results=[]
    for visit in visits:
        path=OPENING/"site-pictures"/f"visit-{visit['move_frame']}.jpg"
        photo=path.read_bytes()
        original,=[p for p in visit["pictures"] if p["frame"]==visit["move_frame"]+16]
        assert sha256(photo).hexdigest()==original["photo"]
        hover=tuple(visit["hover"])
        view=agent.cave_image(photo,bands=True,requested=agent.cave_site_rows(hover[1]))
        old=agent.cave_tooltip(view,hover,(64,56),agent.CAVE_RECIPES)
        full=agent.cave_printed_generator(view,hover)
        expected=visit["site"]==[172,284]
        assert full==expected and old==original["recipe"]
        results.append(dict(photo=original["photo"],frame=original["frame"],old=old,full_generator=full))
    positive=agent.cave_image((later/"cave_build_offer-388.jpg").read_bytes(),bands=True).full().copy()
    smelter=agent.cave_image((OPENING/"site-pictures/visit-1444.jpg").read_bytes(),bands=True).full().copy()
    pt=(428,252)
    printed=agent.CAVE_GENERATOR_TEXT
    def cell(point,index,offset=0,count=1):
        x,y=point[0]+31+index*8,point[1]+53+offset
        return x,y,x+count*8,y+16

    tested=[]
    def check(name,img,point=pt):
        if agent.cave_printed_generator(img,point):
            raise ValueError("Accepted altered offer: "+name)
        tested.append(name)

    # Substitute actual printed glyphs from the same game's menus.
    changes=[("W key",positive,pt,1,1,22),
             ("six iron",positive,pt,printed.index('6'),printed.index('1'),0),
             ("one stone",positive,pt,printed.index('1'),printed.index('6'),0),
             ("three iron",smelter,(140,220),"[Q] Smelter - 3".index("3"),printed.index("1"),0),
             ("two iron",smelter,(140,220),"[Q] Smelter - 3 energy / 2".index("2"),printed.index("1"),0),
             ("five stone",smelter,(140,220),"[Q] Smelter - 3 energy / 2 iron / 5".index("5"),printed.index("6"),0),
             ("extra digit after six",positive,pt,printed.index("1"),printed.index("6")+1,0),
             ("changed generator name",positive,pt,printed.index("s"),printed.index("G"),0)]
    for name,donor,point,old,new,dy in changes:
        img=positive.copy()
        img.paste(donor.crop(cell(point,old,dy)),cell(pt,new))
        check(name,img)
    for name,start,length in (("no key",0,3),("no recipe",4,9),("no iron unit",18,4),("clipped stone",29,3)):
        img=positive.copy()
        img.paste((20,20,20),cell(pt,start,count=length))
        check(name,img)
    # Entirely unrelated rendering and a tooltip clipped by the physical picture edge.
    check("blank screen",Image.new("RGB",positive.size))
    check("right edge",positive,(900,252))
    check("bottom edge",positive,(428,500))
    # Eligibility at the actually missed site uses ordinary reconciliation, including price.
    v=visits[0]
    photo=(OPENING/"site-pictures"/f"visit-{v['move_frame']}.jpg").read_bytes()
    hover=tuple(v["hover"]); view=agent.cave_image(photo,bands=True,requested=agent.cave_site_rows(hover[1]))
    for iron,stone,expected in ((1,6,True),(0,23,False),(1,5,False)):
        mgr=agent.CaveManager()
        mgr.order=agent.CaveOrder("inspect site",hover,1.,frame=20,hover=hover)
        action=mgr.reconcile(view,{},2.,4,iron,stone)
        assert (action==("press_key",{"key":"q"}))==expected
        if expected:
            assert mgr.reconcile(view,{},2.4,4,iron,stone)==("skip",{})
            assert not mgr.built
            mgr.reconcile(view,{},2.8,4,iron,stone-6)
            assert mgr.built=={hover}
    return dict(original_visits=results,altered_offers_rejected=tested,affordability_and_debit_cases=3)


if __name__=="__main__":
    helpers,kit,later,candidate=map(Path,sys.argv[1:])
    print(json.dumps(read(helpers,kit,later,candidate),indent=2))
