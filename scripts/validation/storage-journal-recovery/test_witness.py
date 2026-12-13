import copy
import unittest
from uuid import UUID
from witness import Hold, plan, verify


def fixture():
    snap={"schema":"schema","tables":{"tracks":[5,"same row digest"]},"refs":{},
          "files":{},"journal":{},"ref_counts":{}}
    def mutation(i,op,new,old,state="PREPARED"):
        snap["journal"][str(i)]=dict(id=str(i),operation_id=str(UUID(int=i)),domain="TRACK",
            storage_root="PUBLIC",mutation_type=op,new_key=new,old_key=old,state=state,attempt_count="0",
            next_attempt_at=None,reason_code=state,created_at="2026-12-01",updated_at="2026-12-01")
    # CREATE referenced pending input, CREATE promoted and staged orphan,
    # REPLACE with referenced new and shared old, REPLACE rollback, DELETE
    # retained, DELETE clean, and a historical DONE row.
    mutation(1,"CREATE","pending",None)
    mutation(2,"CREATE","unattached",None)
    mutation(3,"REPLACE","new","shared")
    mutation(4,"REPLACE","unattached2","protected")
    mutation(5,"DELETE",None,"protected")
    mutation(6,"DELETE",None,"expired")
    mutation(7,"CREATE","protected",None,"DONE")
    for k in ["pending","new","shared","protected"]:
        snap["refs"]["PUBLIC/"+k]=["ALBUM"] if k=="shared" else ["TRACK"]
    for k in ["pending","unattached","new","shared","unattached2","protected","expired","other"]:
        snap["files"]["PUBLIC/"+k]=[101,k+" digest"]
    snap["files"]["PUBLIC/.staging/"+str(UUID(int=2))+"/unattached"]=[44,"staged"]
    return snap


class WitnessTest(unittest.TestCase):
    def test_all_mutations_and_idempotent_media(self):
        before=fixture()
        p=plan(before,6,1)
        self.assertEqual(set(p["reasons"].values()),{"RECOVERED_CREATE_COMMIT","RECOVERED_NEW_DELETE",
            "SHARED_REFERENCE_RETAINED","RECOVERED_DELETE_ROLLBACK","RECOVERED_OLD_DELETE"})
        self.assertEqual(len(p["delete"]),4)
        after=copy.deepcopy(before)
        for k in p["delete"]:del after["files"][k]
        for rid,r in p["reasons"].items():
            after["journal"][rid].update(state="DONE",reason_code=r,attempt_count="1",updated_at="2026-12-06")
        verify(before,after,p)
        for kind in ("old-shared","table","done-row","cohort","retry","reason","clock","unowned-file"):
            with self.subTest(kind=kind):
                changed=copy.deepcopy(after)
                if kind=="old-shared":changed["files"].pop("PUBLIC/shared")
                if kind=="table":changed["tables"]["tracks"][1]="wrong"
                if kind=="done-row":changed["journal"]["7"]["reason_code"]="wrong"
                if kind=="cohort":changed["journal"].pop("1")
                if kind=="retry":changed["journal"]["2"]["attempt_count"]="2"
                if kind=="reason":changed["journal"]["3"]["reason_code"]="wrong"
                if kind=="clock":changed["journal"]["5"]["updated_at"]="2000-01-01"
                if kind=="unowned-file":changed["files"]["PUBLIC/other"][1]="wrong"
                with self.assertRaises(Hold):verify(before,changed,p)

    def test_ambiguous_reference_and_absent_source(self):
        for field in ("case_alias","legacy-file","missing","private-shared","shape","attempt","wrong-root"):
            with self.subTest(field=field):
                s=fixture()
                if field=="case_alias":s["files"]["PUBLIC/SHARED"]=[1,"a"]
                if field=="missing":s["files"].pop("PUBLIC/pending")
                if field=="shape":s["journal"]["1"]["old_key"]="unexpected"
                if field=="attempt":s["journal"]["1"]["attempt_count"]="1"
                if field=="wrong-root":s["journal"]["1"]["storage_root"]="PRIVATE"
                if field in ("legacy-file","private-shared"):
                    s["journal"]["1"].update(storage_root="PRIVATE",domain="QUESTION")
                    s["files"]["PRIVATE/pending"]=[1,"a"]
                    s["refs"]["PRIVATE/pending"]=["LEGACY_CERTIFICATION_FILE" if field=="legacy-file" else "NOTICE"]
                with self.assertRaises(Hold):plan(s,6,1)

    def test_replaced_existing_new_and_now_unreferenced_old(self):
        s=fixture()
        del s["refs"]["PUBLIC/shared"]
        p=plan(s,6,1)
        self.assertEqual(p["reasons"]["3"],"RECOVERED_OLD_DELETE")
        self.assertIn("PUBLIC/shared",p["delete"])


if __name__=="__main__":
    unittest.main()
