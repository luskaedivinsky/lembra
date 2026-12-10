// SPDX-License-Identifier: GPL-3.0-only
package io.github.luskaedivinsky.lembra

import android.content.Context
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.LocalDate

data class Person(val id: String, val name: String, val day: Int, val month: Int,
                  val next: String, val days: Int)

object Backend {
    private var api: PyObject? = null
    @Synchronized fun call(context: Context, method: String, vararg args: Any): PyObject {
        val instance = api ?: Python.getInstance().getModule("lembra.mobile")
            .callAttr("MobileAPI", File(context.filesDir, "birthdays.sqlite3").absolutePath)
            .also { api = it }
        return requireNotNull(instance.callAttr(method, *args))
    }
    fun people(context: Context, today: LocalDate = LocalDate.now()): List<Person> {
        val array = JSONArray(call(context, "people", today.toString()).toString())
        return (0 until array.length()).map {
            val p = array.getJSONObject(it)
            Person(p.getString("id"), p.getString("name"), p.getInt("day"),
                p.getInt("month"), p.getString("next_date"), p.getInt("days"))
        }
    }
    fun records(context: Context): List<JSONObject> {
        val array = JSONArray(call(context, "calendar_records").toString())
        return (0 until array.length()).map { array.getJSONObject(it) }
    }
}
