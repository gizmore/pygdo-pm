from gdo.base.GDT import GDT
from gdo.base.GDO import GDO
from gdo.base.GDO_Module import GDO_Module
from gdo.base.Application import Application
from gdo.base.Message import Message
from gdo.base.Trans import t, sitename
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_User import GDT_User
from gdo.pm.GDO_PM import GDO_PM
from gdo.pm.GDO_PMFolder import GDO_PMFolder
from gdo.ui.GDT_Link import GDT_Link
from gdo.ui.GDT_Page import GDT_Page


class module_pm(GDO_Module):

    def __init__(self):
        super().__init__()
        self._priority = 30

    def gdo_friendencies(self):
        return [
            'gpg',
            'mail',
        ]

    def gdo_classes(self) -> list[type[GDO]]:
        return [
            GDO_PMFolder,
            GDO_PM,
        ]

    async def gdo_install(self):
        GDO_PMFolder.blank({
            'pmf_id': '1',
            'pmf_name': 'InBox',
            'pmf_owner': None,
        }).soft_replace()
        GDO_PMFolder.blank({
            'pmf_id': '2',
            'pmf_name': 'SentBox',
            'pmf_owner': None,
        }).soft_replace()

    def gdo_module_config(self) -> list[GDT]:
        return [
            GDT_Bool('mail_on_pm').initial('1'),
            GDT_Bool('welcome_pm').initial('0'),
            GDT_User('welcome_pm_sender').not_null().initial('1'),
        ]

    def cfg_email_on_pm(self) -> bool:
        return self.get_config_value('mail_on_pm')

    def cfg_welcome_pm(self) -> bool:
        return self.get_config_value('welcome_pm')

    def cfg_welcome_sender(self) -> GDO_User:
        return self.get_config_value('welcome_pm_sender')

    def gdo_user_settings(self) -> list[GDT]:
        settings = []
        if self.cfg_email_on_pm():
            settings.append(GDT_Bool('email_on_pm').not_null().initial('0'))
        return settings

    def gdo_load_scripts(self, page: GDT_Page):
        self.add_js('js/pygdo-pm.js')
        self.add_css('css/pygdo-pm.css')

    def gdo_init_sidebar(self, page: 'GDT_Page'):
        user = GDO_User.current()
        if user.is_authenticated() and user.is_persisted():
            count = int(GDO_PM.unread_count(user))
            badge = f'<span data-pm-unread>{count}</span>'
            page._right_bar.add_field(GDT_Link().icon('message').href(self.href('overview')).text('link_pm', (badge,)))

    def gdo_subscribe_events(self):
        self.subscribe('web_heartbeat', self.on_web_heartbeat)
        Application.EVENTS.subscribe('user_created', self.on_user_created)
        Application.EVENTS.subscribe('user_login', self.on_user_login)
        Application.EVENTS.subscribe('user_profile_links', self.on_user_profile_links)

    async def on_web_heartbeat(self, user: GDO_User, topics, data):
        if 'pm_unread' in topics and user.is_authenticated() and user.is_persisted():
            data['pm_unread'] = int(GDO_PM.unread_count(user))

    async def on_user_created(self, user: GDO_User):
        if not self.cfg_welcome_pm():
            return
        from gdo.pm.method.send import send
        send().send_pm(self.cfg_welcome_sender(), user, t('welcome_pm_title'), t('welcome_pm_body', (user.render_name(), sitename())))

    async def on_user_login(self, user: GDO_User):
        """Deliver unread PMs privately through the connector account that logged in."""
        # Unit tests have no connector event loop to receive the delivery.
        if Application.is_unit_test():
            return
        owner = user.get_effective_user()
        unread = (GDO_PM.table().select().where(
            f'pm_owner={owner.get_id()} AND pm_read IS NULL'
        ).order('pm_created ASC').exec().fetch_all())
        for pm in unread:
            await self.deliver_pm(user, owner, pm)

    async def deliver_pm(self, user: GDO_User, owner: GDO_User, pm: GDO_PM):
        """Render and mark a PM through ``pm.view``, then send it privately."""
        from gdo.pm.method.view import view

        server = user.get_server()
        method = view().env_http(False).env_user(owner).env_server(server)
        card = await method.input('id', str(pm.get_id())).execute()
        mode = server.get_connector().get_render_mode()
        message = Message('', mode).env_user(user).env_server(server).result(card.render(mode))
        await server.get_connector().send_to_user(message)

    def on_user_profile_links(self, user: GDO_User, links):
        viewer = GDO_User.current()
        if viewer.is_member():
            links.add_field(GDT_Link().href(self.href('send', f'&to={user.get_id()}')).icon('edit').text('link_pm_compose'))
