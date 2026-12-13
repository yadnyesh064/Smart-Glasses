package com.example.glasses

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

/** Forwards Google Maps navigation notifications to the glasses display.
 *  Enable in: Settings > Notifications > Notification access. Notification text format can change between Maps versions. */
class NavNotificationService : NotificationListenerService() {
    override fun onNotificationPosted(sbn: StatusBarNotification) {
        if (sbn.packageName != "com.google.android.apps.maps" || !GlassesBle.connected) return
        val e = sbn.notification.extras
        val title = e.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = e.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        GlassesBle.showText("${title.take(10)}|${text.take(10)}")
    }
}
