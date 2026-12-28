import json
import unittest
from unittest.mock import patch
import native_agent as n

class Tests(unittest.TestCase):
    def msg(self,text="/agy hello",**extra):
        return dict(text=text,chat={"id":123,"type":"private"},message_id=9,date=100,**extra)
    def parse(self,msg,**kw):
        args=dict(owner_id="123",sender_id="123",sender_is_bot=False,bot_username="test_bot",max_age=180,now=101)
        args.update(kw);return n.parse_owner_command(msg,**args)
    def test_owner_and_command(self):
        self.assertEqual(self.parse(self.msg())["text"],"hello")
        self.assertEqual(self.parse(self.msg("/agy_on"))["op"],"enable")
        self.assertEqual(self.parse(self.msg("/agy")) ,{"help":True})
        self.assertIsNone(self.parse(self.msg("/agy@other hello")))
    def test_private_fresh_nonforwarded(self):
        for msg in [self.msg(forward_origin={"type":"user"}),self.msg(via_bot={"id":1}),dict(self.msg(),chat={"id":-5,"type":"supergroup"}),dict(self.msg(),date=1)]:
            if msg["date"]==1:
                self.assertIsNone(self.parse(msg,now=500))
            else:self.assertIsNone(self.parse(msg))
        self.assertIsNone(self.parse(self.msg(),sender_id="5"))
        self.assertIsNone(self.parse(self.msg(),sender_is_bot=True))
        self.assertFalse(n.is_command("hello"))
    def test_no_retry_or_fallback(self):
        seen=[]
        def trans(*args):
            seen.append(args);raise TimeoutError()
        with patch.object(n.home_shared,"_request_context",return_value=("https://example.test",{})):
            result=n.execute(self.parse(self.msg()),transport=trans)
        self.assertEqual(len(seen),1);self.assertIn("没有换粮",result)
    def test_owner_message_only(self):
        calls=[]
        def trans(url,wire,headers,deadline):
            calls.append((url,json.loads(wire)));return 200,b'{"ok":true,"text":"native output","stopReason":"end_turn"}'
        with patch.object(n.home_shared,"_request_context",return_value=("https://example.test",{})):
            self.assertEqual(n.execute(self.parse(self.msg()),transport=trans),"native output")
        self.assertEqual(calls[0][1]["text"],"hello")
        self.assertNotIn("messages",calls[0][1])
if __name__=="__main__":unittest.main()
