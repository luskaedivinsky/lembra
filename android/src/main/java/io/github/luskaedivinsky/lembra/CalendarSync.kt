// SPDX-License-Identifier: GPL-3.0-only
package io.github.luskaedivinsky.lembra

import android.Manifest
import android.content.ContentProviderOperation
import android.content.ContentValues
import android.content.Context
import android.content.pm.PackageManager
import android.provider.CalendarContract
import androidx.core.content.ContextCompat
import java.util.UUID

data class DeviceCalendar(val id: Long, val label: String, val identity: String,
                          val alertLimit: Int)

/** Only events carrying this installation's marker are managed. No remote credentials. */
object CalendarSync {
    private val events = CalendarContract.Events.CONTENT_URI
    private val reminders = CalendarContract.Reminders.CONTENT_URI
    fun preferences(context: Context) = context.getSharedPreferences("calendar", Context.MODE_PRIVATE)
    fun permitted(context: Context) = listOf(Manifest.permission.READ_CALENDAR,
        Manifest.permission.WRITE_CALENDAR).all {
        ContextCompat.checkSelfPermission(context, it) == PackageManager.PERMISSION_GRANTED
    }
    fun calendars(context: Context): List<DeviceCalendar> {
        if (!permitted(context)) return emptyList()
        val result = mutableListOf<DeviceCalendar>()
        context.contentResolver.query(CalendarContract.Calendars.CONTENT_URI,
            arrayOf("_id", "calendar_displayName", "account_name", "account_type", "name",
                "allowedReminders", "maxReminders"), "calendar_access_level>=?", arrayOf("500"), null)?.use { c ->
            while (c.moveToNext()) {
                val identity = listOf(c.getString(2), c.getString(3), c.getString(4)).joinToString("\n")
                val allowed = c.getString(5)?.split(",") ?: emptyList()
                result += DeviceCalendar(c.getLong(0), "${c.getString(1)} · ${c.getString(2)}",
                    identity, if ("1" in allowed) c.getInt(6).coerceIn(0, 2) else 0)
            }
        }
        return result
    }
    @Synchronized fun connect(context: Context, calendar: DeviceCalendar) {
        val prefs = preferences(context)
        if (!prefs.contains("installation")) {
            check(prefs.edit().putString("installation", UUID.randomUUID().toString()).commit())
        }
        check(prefs.edit().putLong("id", calendar.id).putString("identity", calendar.identity)
            .putString("label", calendar.label).commit())
    }
    @Synchronized fun disconnect(context: Context) {
        // Keep installation marker so reconnecting to this calendar cannot duplicate events.
        preferences(context).edit().remove("id").remove("identity").remove("label").apply()
    }
    @Synchronized fun sync(context: Context): Int {
        val prefs = preferences(context)
        val calendarId = prefs.getLong("id", -1)
        if (calendarId < 0) return 0
        check(permitted(context)) { "Permissão de agenda revogada. Reconecte nas configurações." }
        val selected = calendars(context).find {
            it.id == calendarId && it.identity == prefs.getString("identity", null)
        } ?: error("A agenda conectada não está disponível. Reconecte sua conta no Android.")
        val installation = requireNotNull(prefs.getString("installation", null))
        val prefix = "Lembra [$installation/"
        val owned = mutableMapOf<String, MutableList<Long>>()
        context.contentResolver.query(events, arrayOf("_id", "description"),
            "calendar_id=? AND deleted=0 AND description LIKE ?",
            arrayOf(calendarId.toString(), "$prefix%"), null)?.use { c ->
            while (c.moveToNext()) {
                val description = c.getString(1) ?: continue
                owned.getOrPut(description) { mutableListOf() }.add(c.getLong(0))
            }
        }
        var count = 0
        for (p in Backend.records(context)) {
            val marker = "$prefix${p.getString("id")}]"
            val ids = owned[marker].orEmpty()
            // Do not guess when somebody has copied an event, preserving its marker.
            check(ids.size <= 1) { "Evento duplicado na agenda. Mantenha apenas uma cópia de ${p.getString("name")}." }
            val eventId = ids.singleOrNull()
            val deleted = p.optBoolean("deleted", false) || p.optInt("deleted", 0) == 1
            if (deleted) {
                if (eventId != null) context.contentResolver.delete(
                    events, "_id=? AND calendar_id=? AND description=?",
                    arrayOf(eventId.toString(), calendarId.toString(), marker))
                continue
            }
            val values = ContentValues().apply {
                put("calendar_id", calendarId)
                put("title", "Aniversário de ${p.getString("name")}")
                put("description", marker)
                put("dtstart", p.getLong("start_ms"))
                putNull("dtend")
                put("duration", "P1D")
                put("eventTimezone", "UTC")
                put("allDay", 1)
                put("rrule", p.getString("rrule"))
                put("availability", CalendarContract.Events.AVAILABILITY_FREE)
                put("hasAlarm", if (selected.alertLimit > 0) 1 else 0)
            }
            val operations = arrayListOf<ContentProviderOperation>()
            if (eventId == null) {
                operations += ContentProviderOperation.newInsert(events).withValues(values).build()
            } else {
                operations += ContentProviderOperation.newUpdate(events)
                    .withSelection("_id=? AND calendar_id=? AND description=?",
                        arrayOf(eventId.toString(), calendarId.toString(), marker))
                    .withValues(values).withExpectedCount(1).build()
                operations += ContentProviderOperation.newDelete(reminders)
                    .withSelection("event_id=?", arrayOf(eventId.toString())).build()
            }
            if (selected.alertLimit > 0) {
                for (minutes in listOf(0, 1440).take(selected.alertLimit)) {
                    val builder = ContentProviderOperation.newInsert(reminders)
                        .withValue("minutes", minutes).withValue("method", CalendarContract.Reminders.METHOD_ALERT)
                    if (eventId == null) builder.withValueBackReference("event_id", 0)
                    else builder.withValue("event_id", eventId)
                    operations += builder.build()
                }
            }
            context.contentResolver.applyBatch(CalendarContract.AUTHORITY, operations)
            count++
        }
        return count
    }
}
