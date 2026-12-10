// SPDX-License-Identifier: GPL-3.0-only
package io.github.luskaedivinsky.lembra

import android.Manifest
import android.app.NotificationManager
import android.content.ContentUris
import android.content.ContentValues
import android.graphics.Bitmap
import android.provider.CalendarContract
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.printToLog
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.rule.GrantPermissionRule
import org.junit.Assert.*
import org.junit.FixMethodOrder
import org.junit.Rule
import org.junit.Test
import org.junit.runners.MethodSorters
import android.provider.MediaStore
import java.time.LocalDate
import java.util.UUID

@FixMethodOrder(MethodSorters.NAME_ASCENDING)
class AndroidTest {
    @get:Rule val permissions: GrantPermissionRule = GrantPermissionRule.grant(
        Manifest.permission.READ_CALENDAR, Manifest.permission.WRITE_CALENDAR,
        Manifest.permission.POST_NOTIFICATIONS)
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()
    private val context get() = InstrumentationRegistry.getInstrumentation().targetContext

    @Test fun aPythonRuntimeAndPersistence() {
        val id = Backend.call(context, "save", "", "Teste Python", 29, 2).toString()
        val p = Backend.people(context, LocalDate.of(2027, 2, 28)).first { it.id == id }
        assertEquals(0, p.days)
        val backup = Backend.call(context, "backup").toString()
        Backend.call(context, "delete", id)
        Backend.call(context, "restore", backup)
        assertEquals(1, Backend.people(context).count { it.id == id })
        Backend.call(context, "delete", id)
    }

    @Test fun bCalendarCreateUpdateDeletePreservesUnrelatedEvents() {
        val resolver = context.contentResolver
        val account = "LembraTest-${UUID.randomUUID()}"
        val calendarsUri = CalendarContract.Calendars.CONTENT_URI.buildUpon()
            .appendQueryParameter(CalendarContract.CALLER_IS_SYNCADAPTER, "true")
            .appendQueryParameter("account_name", account)
            .appendQueryParameter("account_type", CalendarContract.ACCOUNT_TYPE_LOCAL).build()
        val calendarUri = requireNotNull(resolver.insert(calendarsUri, ContentValues().apply {
            put("account_name", account); put("account_type", CalendarContract.ACCOUNT_TYPE_LOCAL)
            put("name", "LembraTest"); put("calendar_displayName", "LembraTest")
            put("calendar_color", -16711936); put("calendar_access_level", 700)
            put("ownerAccount", account); put("visible", 1); put("sync_events", 1)
            put("allowedReminders", "1"); put("maxReminders", 5)
        }))
        val calendarId = ContentUris.parseId(calendarUri)
        val personId = Backend.call(context, "save", "", "Agenda teste", 31, 12).toString()
        try {
            val unrelated = requireNotNull(resolver.insert(CalendarContract.Events.CONTENT_URI, ContentValues().apply {
                put("calendar_id", calendarId); put("title", "Não alterar")
                put("dtstart", 1900000000000L); put("dtend", 1900003600000L); put("eventTimezone", "UTC")
            }))
            CalendarSync.connect(context, CalendarSync.calendars(context).first { it.id == calendarId })
            CalendarSync.sync(context)
            CalendarSync.sync(context)
            fun eventIds(): List<Long> {
                val result = mutableListOf<Long>()
                resolver.query(CalendarContract.Events.CONTENT_URI, arrayOf("_id"),
                    "calendar_id=? AND deleted=0 AND description LIKE ?",
                    arrayOf(calendarId.toString(), "%$personId%"), null)?.use { c ->
                    while (c.moveToNext()) result += c.getLong(0)
                }
                return result
            }
            val ids = eventIds()
            assertEquals(1, ids.size)
            Backend.call(context, "save", personId, "Agenda editada", 29, 2)
            CalendarSync.sync(context)
            assertEquals(ids, eventIds())
            resolver.query(ContentUris.withAppendedId(CalendarContract.Events.CONTENT_URI, ids.single()),
                arrayOf("title", "rrule"), null, null, null)!!.use {
                assertTrue(it.moveToFirst())
                assertEquals("Aniversário de Agenda editada", it.getString(0))
                assertEquals("FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1", it.getString(1))
            }
            resolver.update(calendarUri, ContentValues().apply { put("maxReminders", 1) }, null, null)
            CalendarSync.sync(context)
            resolver.query(CalendarContract.Reminders.CONTENT_URI, arrayOf("_id"),
                "event_id=?", arrayOf(ids.single().toString()), null)!!.use {
                assertEquals(1, it.count)
            }
            Backend.call(context, "delete", personId)
            CalendarSync.sync(context)
            assertTrue(eventIds().isEmpty())
            resolver.query(unrelated, arrayOf("title"), null, null, null)!!.use {
                assertTrue(it.moveToFirst()); assertEquals("Não alterar", it.getString(0))
            }
        } finally {
            CalendarSync.disconnect(context)
            Backend.call(context, "delete", personId)
            resolver.delete(calendarUri, null, null)
        }
    }

    @Test fun cNotificationDeduplication() {
        val today = LocalDate.now()
        val id = Backend.call(context, "save", "", "Aviso teste", today.dayOfMonth, today.monthValue).toString()
        val manager = context.getSystemService(NotificationManager::class.java)
        try {
            Backend.call(context, "unclaim", id, today.toString())
            ReminderWorker.deliver(context, today)
            // notify() posts asynchronously through the system service.
            compose.waitUntil(10_000) { manager.activeNotifications.any { it.tag == id } }
            assertEquals(0, ReminderWorker.deliver(context, today))
        } finally {
            // A failed assertion must not leave a birthday in the next UI test.
            Backend.call(context, "delete", id)
            manager.cancelAll()
        }
    }

    @Test fun dCreateBirthdayThroughNativeUI() {
        // Lista limpa e tela recriada: o teste não depende do que os anteriores deixaram.
        Backend.people(context).forEach { Backend.call(context, "delete", it.id) }
        compose.activityRule.scenario.recreate()
        fun editorOpen() = compose.onAllNodes(androidx.compose.ui.test.hasText("Novo aniversário"))
            .fetchSemanticsNodes().isNotEmpty()
        // Enquanto a lista carrega o botão ignora toques, então tenta de novo até o editor abrir.
        val deadline = System.currentTimeMillis() + 30_000
        while (!editorOpen()) {
            check(System.currentTimeMillis() < deadline) { "editor de novo aniversário não abriu em 30 s" }
            compose.onNodeWithText("+  Aniversário").performClick()
            compose.waitForIdle()
            if (!editorOpen()) Thread.sleep(500)
        }
        compose.onNodeWithText("Nome").performTextInput("Pessoa interface")
        compose.onNodeWithText("Dia", substring = false).performTextInput("15")
        compose.onNodeWithText("Mês").performTextInput("8")
        compose.onNodeWithText("Salvar", substring = false).performClick()
        compose.waitUntil(30_000) {
            Backend.people(context).any { it.name == "Pessoa interface" } &&
                compose.onAllNodes(androidx.compose.ui.test.hasText("Pessoa interface")).fetchSemanticsNodes().isNotEmpty()
        }
        compose.onNodeWithText("Pessoa interface").performScrollTo().assertIsDisplayed()
        // Não deixa a pessoa de teste nas capturas de tela dos testes seguintes.
        Backend.people(context).filter { it.name == "Pessoa interface" }
            .forEach { Backend.call(context, "delete", it.id) }
    }

    @Test fun eGiftIdeasThroughNativeUI() {
        val id = Backend.call(context, "save", "", "Joana Presente", 3, 5).toString()
        try {
            showsAfterReopening("Joana Presente")
            compose.onNodeWithContentDescription("Ideias de presente para Joana Presente").performClick()
            compose.waitUntil("painel de presentes com ideias", 30_000) {
                compose.onAllNodes(androidx.compose.ui.test.hasText("Sortear outras ideias")).fetchSemanticsNodes().isNotEmpty()
            }
            // Tratamento sugerido pelo nome, ainda não salvo.
            assertTrue(Backend.giftProfile(context, id).suggested)
            compose.onNodeWithText("Sugerido pelo nome. Pode mudar.").performScrollTo().assertIsDisplayed()
            compose.onNodeWithText("Trabalho").performScrollTo().performClick()
            compose.waitUntil("relação Trabalho salva", 30_000) { Backend.giftProfile(context, id).relation == "trabalho" }
            // Faixa nova, até R$ 500.
            compose.onNodeWithText("R$ 300 a R$ 500").performScrollTo().performClick()
            compose.waitUntil("faixa até R$ 500 salva", 30_000) { Backend.giftProfile(context, id).budget == "ate500" }
            compose.waitForIdle()
            saveScreenshot("android-gifts.png")
            val profile = Backend.giftProfile(context, id)
            assertEquals(listOf("ate50", "ate150", "ate300", "ate500"), profile.budgets.map { it.first })
            val ideas = Backend.giftIdeas(context, id, "f", "trabalho", "ate500", false)
            assertEquals(4, ideas.gifts.size)
            assertTrue(ideas.message.contains("Joana"))
        } finally {
            Backend.call(context, "delete", id)
        }
    }

    @Test fun zPreview() {
        val today = LocalDate.now()
        listOf("Ana Lima" to today, "Bruno Santos" to today.plusDays(2),
            "Carolina" to today.plusDays(9)).forEach { (name, date) ->
            Backend.call(context, "save", "", name, date.dayOfMonth, date.monthValue)
        }
        compose.activityRule.scenario.recreate()
        compose.waitForIdle()
        compose.waitUntil(30_000) {
            compose.onAllNodes(androidx.compose.ui.test.hasText("Ana Lima")).fetchSemanticsNodes().isNotEmpty()
        }
        saveScreenshot("android-preview.png")
    }

    /**
     * Reabre a tela e espera a pessoa aparecer na lista. No emulador do CI a primeira carga
     * depois de recriar a Activity às vezes não chega; uma segunda reabertura resolve. Se
     * nem assim aparecer, a árvore da tela vai para o logcat (tag LembraTest) antes de falhar.
     */
    private fun showsAfterReopening(name: String) {
        fun shown() = compose.onAllNodes(androidx.compose.ui.test.hasText(name))
            .fetchSemanticsNodes().isNotEmpty()
        assertTrue("$name não foi salvo no núcleo", Backend.people(context).any { it.name == name })
        repeat(2) { attempt ->
            compose.activityRule.scenario.recreate()
            val deadline = System.currentTimeMillis() + 20_000
            while (System.currentTimeMillis() < deadline) {
                compose.waitForIdle()
                if (shown()) return
                Thread.sleep(250)
            }
            compose.onRoot(useUnmergedTree = true).printToLog("LembraTest")
            android.util.Log.w("LembraTest", "tentativa ${attempt + 1}: $name ainda não está na lista")
        }
        fail("$name não apareceu na lista depois de reabrir a tela duas vezes")
    }

    private fun saveScreenshot(name: String) {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        instrumentation.uiAutomation.takeScreenshot().useBitmap { bitmap ->
            // Shared media survives AGP uninstalling the app after instrumentation.
            val uri = requireNotNull(context.contentResolver.insert(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI, ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, name)
                    put(MediaStore.Images.Media.MIME_TYPE, "image/png")
                    put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Lembra")
                }))
            requireNotNull(context.contentResolver.openOutputStream(uri)).use {
                check(bitmap.compress(Bitmap.CompressFormat.PNG, 100, it))
            }
        }
    }
    private fun Bitmap.useBitmap(action: (Bitmap) -> Unit) { try { action(this) } finally { recycle() } }
}
