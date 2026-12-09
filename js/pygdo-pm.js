"use strict";
window.gdo ??= {};
window.gdo.pm = {
    gdo_init() {
        const badge = document.querySelector('[data-pm-unread]');
        if (!badge) return;
        window.gdo.heartbeat?.subscribe('pm_unread', window.gdo.config?.webHeartbeatMs ?? 15000, (count) => {
            if (Number.isInteger(count) && count >= 0) badge.textContent = String(count);
        });
    },
};
