// SPDX-License-Identifier: GPL-3.0-only
package io.github.luskaedivinsky.lembra

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import java.time.LocalDate
import java.time.LocalTime
import java.util.concurrent.TimeUnit

class ReminderWorker(context: Context, params: WorkerParameters) : Worker(context, params) {
    override fun doWork(): Result {
        val context = applicationContext
        // A calendar permission/network error must not suppress offline reminders.
        val synced = runCatching { CalendarSync.sync(context) }
        CalendarSync.preferences(context).edit()
            .putString("last_error", synced.exceptionOrNull()?.message).apply()
        return try {
            if (LocalTime.now().hour >= 9) deliver(context, LocalDate.now())
            if (synced.isFailure && runAttemptCount < 2) Result.retry() else Result.success()
        } catch (_: Exception) {
            if (runAttemptCount < 2) Result.retry() else Result.failure()
        }
    }
    companion object {
        const val CHANNEL = "birthdays"
        fun schedule(context: Context) {
            WorkManager.getInstance(context).enqueueUniquePeriodicWork("birthdays-hourly",
                ExistingPeriodicWorkPolicy.KEEP,
                PeriodicWorkRequestBuilder<ReminderWorker>(1, TimeUnit.HOURS).build())
        }
        fun now(context: Context) {
            WorkManager.getInstance(context).enqueueUniqueWork("birthdays-now",
                ExistingWorkPolicy.APPEND_OR_REPLACE, OneTimeWorkRequestBuilder<ReminderWorker>().build())
        }
        @Synchronized fun deliver(context: Context, today: LocalDate): Int {
            val system = context.getSystemService(NotificationManager::class.java)
            system.createNotificationChannel(NotificationChannel(CHANNEL, "Aniversários",
                NotificationManager.IMPORTANCE_DEFAULT))
            if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context,
                    Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return 0
            val notifications = NotificationManagerCompat.from(context)
            if (!notifications.areNotificationsEnabled() ||
                system.getNotificationChannel(CHANNEL).importance == NotificationManager.IMPORTANCE_NONE) return 0
            val intent = PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            var count = 0
            for (p in Backend.people(context, today).filter { it.days == 0 }) {
                if (!Backend.call(context, "claim", p.id, today.toString()).toBoolean()) continue
                try {
                    notifications.notify(p.id, 0, NotificationCompat.Builder(context, CHANNEL)
                        .setSmallIcon(R.drawable.ic_notification)
                        .setContentTitle("Hoje é aniversário de ${p.name}")
                        .setContentText("Um nome. Uma data. Um carinho.")
                        .setContentIntent(intent).setAutoCancel(true)
                        .setVisibility(NotificationCompat.VISIBILITY_PRIVATE).build())
                    count++
                } catch (e: Exception) {
                    Backend.call(context, "unclaim", p.id, today.toString())
                    throw e
                }
            }
            return count
        }
    }
}
