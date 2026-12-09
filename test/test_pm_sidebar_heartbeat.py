import unittest
from unittest.mock import Mock, patch

from gdo.pm.module_pm import module_pm


class PMHeartbeatTest(unittest.IsolatedAsyncioTestCase):
    async def test_only_authenticated_users_get_their_own_unread_count(self):
        module = module_pm()
        user = Mock()
        with patch('gdo.pm.module_pm.GDO_PM.unread_count', return_value='0') as unread:
            data = {}
            user.is_authenticated.return_value = False
            await module.on_web_heartbeat(user, {'pm_unread'}, data)
            user.is_authenticated.return_value = True
            user.is_persisted.return_value = False
            await module.on_web_heartbeat(user, {'pm_unread'}, data)
            user.is_persisted.return_value = True
            await module.on_web_heartbeat(user, {'online'}, data)
            unread.assert_not_called()
            self.assertEqual({}, data)
            await module.on_web_heartbeat(user, {'pm_unread'}, data)
            unread.assert_called_once_with(user)
            self.assertEqual({'pm_unread': 0}, data)

    def test_sidebar_marks_only_the_numeric_count_for_updates(self):
        module = module_pm()
        user, page, link = Mock(), Mock(), Mock()
        link.icon.return_value = link.href.return_value = link.text.return_value = link
        with (patch.object(module, 'href', return_value='/pm.overview.html'),
              patch('gdo.pm.module_pm.GDO_User.current', return_value=user),
              patch('gdo.pm.module_pm.GDO_PM.unread_count', return_value='3'),
              patch('gdo.pm.module_pm.GDT_Link', return_value=link)):
            module.gdo_init_sidebar(page)
        link.text.assert_called_once_with('link_pm', ('<span data-pm-unread>3</span>',))
        page._right_bar.add_field.assert_called_once_with(link)
