import json
import os
import unittest
from unittest.mock import patch
import native_agent as n
import home_shared

class Test(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        self.env=patch.dict(os.environ,{"AIONSHOME_TG_NATIVE_NORMAL":"1"})
        self.env.start()
        self.ctx=patch.object(home_shared,"_request_context",return_value=("https://example.invalid",{}))
        self.ctx.start()
        self.addCleanup(self.env.stop);self.addCleanup(self.ctx.stop)
        self.args=dict(owner_id="100",chat_id="100",sender_id="100",chat_kind="private",message_id="9",sender_is_bot=False,direct_text="hello",msg_date=100,max_age=120,now=101)
        self.state="enabled"
    def transport(self,url,data,headers,deadline):
        d=json.loads(data);self.calls.append(d)
        return 200,json.dumps({"ok":True,"state":self.state} if d["op"]=="status" else {"ok":True,"text":"hi","stopReason":"end_turn"}).encode()
    def select(self,**changes):
        return n.select_normal(**{**self.args,**changes},transport=self.transport)
    def test_owner_normal_one_native_turn(self):
        identity=self.select();p=n.native_prompt("【记忆】\n一起看雪",[{"role":"user","content":"下雪了"}]);r=n.generate_normal(identity,p,transport=self.transport)
        self.assertEqual(r["text"],"hi");self.assertEqual([x["op"] for x in self.calls],["status","chat"]);self.assertIn("一起看雪",self.calls[1]["text"])
    def test_default_off_zero_request(self):
        with patch.dict(os.environ,{"AIONSHOME_TG_NATIVE_NORMAL":"0"}):self.assertIsNone(self.select())
        self.assertEqual(self.calls,[])
    def test_disabled_existing_route(self):
        self.state="disabled";self.assertIsNone(self.select());self.assertEqual(len(self.calls),1)
    def test_nonowner_and_group_and_forward_and_old_no_request(self):
        for c in ({"sender_id":"101"},{"chat_id":"-100","chat_kind":"big_group"},{"direct_text":None},{"sender_is_bot":True},{"msg_date":0,"now":1000},{"direct_text":"/start"}):self.assertIsNone(self.select(**c))
        self.assertEqual(self.calls,[])
    def test_offline_not_fallback(self):
        self.state="offline"
        with self.assertRaises(home_shared.Refused):self.select()
    def test_uncertain_one_request(self):
        identity=self.select()
        def fail(*args):self.calls.append("failed");raise TimeoutError()
        with self.assertRaises(home_shared.Refused):n.generate_normal(identity,"prompt",transport=fail)
        self.assertEqual(self.calls[-1],"failed");self.assertEqual(len(self.calls),2)
    def test_long_context_not_truncated(self):
        history=[{"role":"user","content":"x"*20000}];p=n.native_prompt("memory",history);self.assertIn(history[0]["content"],p)
        with self.assertRaises(home_shared.Refused):n.native_prompt("memory",[{"role":"user","content":"x"*140000}])
    def test_no_images(self):
        with self.assertRaises(home_shared.Refused):n.native_prompt("memory",[{"role":"user","content":[{"type":"image"}]}])
