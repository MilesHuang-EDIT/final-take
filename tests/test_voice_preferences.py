"""Local language preferences must never grant or transfer consent."""
import tempfile
from pathlib import Path
from unittest import TestCase, mock
from scripts import voice_manifest as vm, voiceover as vo


class PreferenceTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.file = self.base / 'voice-preferences.local.json'
        patch = mock.patch.object(vm, 'PREFERENCES_FILE', self.file)
        patch.start()
        self.addCleanup(patch.stop)
        self.profile = dict(model='0.6B', mode='custom')
        for lang, names in [('Chinese', vm.SPEAKERS), ('English', vm.SPEAKERS[::-1])]:
            self.profile[lang] = dict(default=names[0], regular=[names[1]],
                                      backup=list(names[2:4]), blocked=list(names[4:]))
        vo.save(self.file, self.profile)
        vo.save(self.base/'text.json', dict(segments=[dict(id='a', text='test')]))
        self.track = dict(language='English', script_file='text.json', sample_ids=['a'], backend='mlx')
        self.record = dict(voiceover=dict(active=True, trials=dict(t=self.track), tracks=dict(t=self.track)))

    def plan(self, purpose='trial'):
        return vm.proposal(self.record, self.base, 't', purpose)

    def test_selection_all_stages(self):
        for lang in ('Chinese', 'English'):
            row = self.profile[lang]
            for purpose in ('trial', 'sample', 'full'):
                self.track.update(language=lang, voice='')
                self.assertEqual(self.plan(purpose)['config']['voice'], row['default'])
                for name in vm.SPEAKERS:
                    self.track.update(voice=name)
                    if name in row['blocked']:
                        with self.assertRaisesRegex(ValueError, '已禁用'):
                            self.plan(purpose)
                    else:
                        self.assertEqual(self.plan(purpose)['config']['voice'], name)

    def test_change_default_invalidates_permission(self):
        plan = self.plan()
        self.track['approvals'] = dict(trial=dict(digest=vm.digest(plan), proposal=plan,
                                                   user_reply='test', source='test'))
        vm.authorized(self.record, self.base, 't', 'trial')
        row = self.profile['English']
        row['default'], row['regular'][0] = row['regular'][0], row['default']
        vo.save(self.file, self.profile)
        with self.assertRaisesRegex(ValueError, '尚未授权'):
            vm.authorized(self.record, self.base, 't', 'trial')
        self.track['voice'] = plan['config']['voice']
        vm.authorized(self.record, self.base, 't', 'trial')

    def test_invalid_profile_and_other_models(self):
        self.profile['Chinese']['blocked'].append(self.profile['Chinese']['default'])
        vo.save(self.file, self.profile)
        with self.assertRaisesRegex(ValueError, '不能重复'):
            self.plan()
        self.track.update(model='1.7B', voice='Vivian')
        self.assertEqual(self.plan()['config']['voice'], 'Vivian')
        self.file.unlink()
        self.track.update(model='0.6B', voice='')
        with self.assertRaisesRegex(ValueError, '请指定'):
            self.plan()

    def test_default_recommendation_and_opt_in_comparison(self):
        for lang in ("Chinese", "English"):
            row = self.profile[lang]
            self.assertEqual(vm.candidates(lang), [row["default"]])
            self.assertEqual(vm.candidates(lang, True), [row["default"], row["regular"][0]])
        self.file.unlink()
        self.assertEqual(len(vm.candidates("English")), 2)
        self.assertEqual(len(vm.candidates("Chinese")), 2)
