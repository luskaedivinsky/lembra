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

data class GiftIdea(val title: String, val detail: String)
data class GiftIdeas(val gifts: List<GiftIdea>, val moment: GiftIdea, val message: String)
/** Opções em pares (chave, rótulo), na ordem definida pelo núcleo Python. */
data class GiftProfile(val gender: String, val relation: String, val budget: String,
                       val suggested: Boolean, val genders: List<Pair<String, String>>,
                       val relations: List<Pair<String, String>>,
                       val budgets: List<Pair<String, String>>)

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

    fun giftProfile(context: Context, personId: String): GiftProfile {
        val p = JSONObject(call(context, "gift_profile", personId).toString())
        fun options(key: String): List<Pair<String, String>> {
            val o = p.getJSONObject(key)
            return o.keys().asSequence().map { it to o.getString(it) }.toList()
        }
        return GiftProfile(p.getString("gender"), p.getString("relation"), p.getString("budget"),
            p.getBoolean("suggested"), options("genders"), options("relations"), options("budgets"))
    }
    fun giftIdeas(context: Context, personId: String, gender: String, relation: String,
                  budget: String, save: Boolean): GiftIdeas {
        val r = JSONObject(call(context, "gift_ideas", personId, gender, relation, budget, save).toString())
        fun idea(o: JSONObject) = GiftIdea(o.getString("title"), o.getString("detail"))
        val gifts = r.getJSONArray("gifts")
        return GiftIdeas((0 until gifts.length()).map { idea(gifts.getJSONObject(it)) },
            idea(r.getJSONObject("moment")), r.getString("message"))
    }
}
