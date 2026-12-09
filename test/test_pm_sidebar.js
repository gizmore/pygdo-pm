const assert = require('node:assert/strict');
const test = require('node:test');

test('the PM badge subscribes and updates only for valid unread counts', () => {
    const badge = {textContent: '3'};
    let update;
    global.window = {gdo: {config: {webHeartbeatMs: 12000}, heartbeat: {subscribe(topic, interval, callback) {
        assert.equal(topic, 'pm_unread');
        assert.equal(interval, 12000);
        update = callback;
    }}}};
    global.document = {querySelector: () => null};
    require('../js/pygdo-pm.js');
    window.gdo.pm.gdo_init();
    assert.equal(update, undefined);
    document.querySelector = () => badge;
    window.gdo.pm.gdo_init();
    update('not a count');
    assert.equal(badge.textContent, '3');
    update(0);
    assert.equal(badge.textContent, '0');
});
