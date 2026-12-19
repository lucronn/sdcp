"""Exercise the startup evidence boundary using original organizer pictures."""
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from PIL import Image
from replay import handout, load_tape

runtime, official, catalog = map(Path,sys.argv[1:4])
sys.path[:0] = [str(runtime),str(official)]
import agent
import jpeg_rows


class StartupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games, cls.images = load_tape()
        cls.fields = json.loads(catalog.read_bytes())["info"]

    def obs(self, number, *, date="july"):
        game = self.games[date]
        row = game["turns"][number]
        obs = handout(game,row,self.images[row["image_sha256"]],self.fields)
        obs.last_action = obs.last_action.copy()
        return obs

    def begun(self):
        nav = agent.DungeonNavigator()
        action = nav.step(self.obs(0))
        self.assertEqual((action.tool,action.params),("press_key",{"key":"Space"}))
        self.assertIsNone(nav.last_scene)
        return nav

    def full_scene(self, nav, obs, **kw):
        with patch.object(agent,"dungeon_scene",wraps=agent.dungeon_scene) as scene:
            action=nav.step(obs,**kw)
        scene.assert_called_once()
        self.assertIsNotNone(nav.last_scene)
        return action

    def test_supported_header_is_the_same_as_the_original_picture(self):
        for jpeg in self.images.values():
            with Image.open(BytesIO(jpeg)) as original:
                full=original.crop((0,0,1600,40))
            strip=jpeg_rows.read_rows(jpeg,1600,1000,1,0,40)
            self.assertEqual(strip.tobytes(),full.tobytes())
            self.assertEqual(agent.dungeon_hud(strip),agent.dungeon_hud(full))

    def test_first_verified_wait_and_following_acknowledgement(self):
        nav=self.begun()
        with patch.object(agent,"dungeon_scene",side_effect=AssertionError("unexpected full scene")):
            for index in (1,2):
                obs=self.obs(index)
                self.assertEqual(nav.step(obs).tool,"skip")
                self.assertEqual((nav.room_memory.frame,nav.room_memory.cadence),(obs.frame,4))
                self.assertIsNone(nav.last_scene)

    def test_zero_or_missing_acknowledgement_forces_full_reading(self):
        for edits in ({'ok':False}, {'error':'bad'}, {'notice':'late'}, {'dropped':[1]}, {'replaced':True},
                      {'tool':'skip'}, {'frame':4}, {'run_frame':3}, {'received_frame':9}, {'run_frame':None}):
            with self.subTest(edits=edits):
                obs=self.obs(1)
                obs.last_action.update(edits)
                self.full_scene(self.begun(),obs)
        obs=self.obs(1)
        obs.last_action={}
        self.full_scene(self.begun(),obs)

    def test_unknown_brief_viewport_fps_or_cadence(self):
        for edits in ({"description":""},{"width":800},{"grid_frames":8},{"fps":30}):
            obs=self.obs(1)
            obs.info.update(edits)
            self.full_scene(self.begun(),obs)

    def test_skipped_decision_or_recognition_request(self):
        self.full_scene(self.begun(),self.obs(2))
        self.full_scene(self.begun(),self.obs(1),require_match=True)

    def test_a_real_playable_picture_gets_a_full_reading(self):
        nav=self.begun()
        obs=self.obs(1)
        obs.image=self.obs(15).image
        self.full_scene(nav,obs)
        self.assertEqual(nav.last_scene[1]["floor"],1)
        self.assertEqual(nav.last_scene[0].count("@"),1)

    def test_the_existing_retry_still_runs_at_two_seconds(self):
        nav=self.begun()
        for i in range(1,10):
            self.assertEqual(nav.step(self.obs(i)).tool,"skip")
        action=self.full_scene(nav,self.obs(10))
        self.assertEqual((action.tool, action.params),("press_key", {"key":"Space"}))

    def test_missing_native_support_or_png_falls_back(self):
        with patch.object(jpeg_rows,"read_rows",return_value=None):
            self.full_scene(self.begun(),self.obs(1))
        obs=self.obs(1)
        with Image.open(BytesIO(obs.image)) as im:
            data=BytesIO()
            im.save(data,format="PNG")
        obs.image=data.getvalue()
        self.full_scene(self.begun(),obs)


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
