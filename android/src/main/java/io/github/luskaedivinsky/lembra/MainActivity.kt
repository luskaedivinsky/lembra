// SPDX-License-Identifier: GPL-3.0-only
package io.github.luskaedivinsky.lembra

import android.Manifest
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.time.LocalDate
import java.util.Locale

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        ReminderWorker.schedule(this)
        setContent {
            val colors = if (isSystemInDarkTheme()) darkColorScheme(primary = Color(0xFFB6D0A3))
                else lightColorScheme(primary = Color(0xFF48623B), background = Color(0xFFFAF9F3),
                    surface = Color(0xFFFAF9F3), secondaryContainer = Color(0xFFE4EBD9))
            MaterialTheme(colorScheme = colors) { LembraScreen() }
        }
    }
}

private fun readBackup(context: Context, uri: Uri): String {
    val output = ByteArrayOutputStream()
    requireNotNull(context.contentResolver.openInputStream(uri)).use { input ->
        val buffer = ByteArray(8192)
        while (true) {
            val count = input.read(buffer)
            if (count < 0) break
            require(output.size() + count <= 2_000_000) { "O backup ultrapassa 2 MB." }
            output.write(buffer, 0, count)
        }
    }
    return output.toString(Charsets.UTF_8.name())
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LembraScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    var people by remember { mutableStateOf(emptyList<Person>()) }
    var query by rememberSaveable { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var editor by remember { mutableStateOf(false) }
    var edited by remember { mutableStateOf<Person?>(null) }
    var settings by remember { mutableStateOf(false) }
    var delete by remember { mutableStateOf<Person?>(null) }
    var gift by remember { mutableStateOf<Person?>(null) }
    val version = remember {
        runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }
            .getOrNull() ?: ""
    }
    var calendars by remember { mutableStateOf<List<DeviceCalendar>?>(null) }
    var calendarLabel by remember { mutableStateOf(CalendarSync.preferences(context).getString("label", null)) }

    fun task(message: String? = null, action: () -> Unit) {
        scope.launch {
            busy = true
            try {
                withContext(Dispatchers.IO) { action() }
                people = withContext(Dispatchers.IO) { Backend.people(context) }
                calendarLabel = CalendarSync.preferences(context).getString("label", null)
                if (message != null) snackbar.showSnackbar(message)
            } catch (e: Exception) {
                snackbar.showSnackbar(e.message?.substringAfter("ValueError: ")?.take(220)
                    ?: "Não foi possível concluir. Tente novamente.")
            } finally { busy = false }
        }
    }
    fun chooseCalendar() {
        scope.launch {
            try {
                calendars = withContext(Dispatchers.IO) { CalendarSync.calendars(context) }
            } catch (_: Exception) { snackbar.showSnackbar("Não foi possível consultar as agendas.") }
        }
    }
    val permissions = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        if (CalendarSync.permitted(context)) chooseCalendar()
        else scope.launch { snackbar.showSnackbar("Sem permissão, os aniversários continuam salvos apenas no Lembra.") }
    }
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        if (it) ReminderWorker.now(context)
        else scope.launch { snackbar.showSnackbar("Notificações não autorizadas. Você pode habilitá-las nas configurações do Android.") }
    }
    val backup = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) task("Backup salvo.") {
            val text = Backend.call(context, "backup").toString()
            requireNotNull(context.contentResolver.openOutputStream(uri, "wt")).use { it.write(text.toByteArray()) }
        }
    }
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("text/calendar")) { uri ->
        if (uri != null) task("Calendário ICS exportado.") {
            val text = Backend.call(context, "export_ics").toString()
            requireNotNull(context.contentResolver.openOutputStream(uri, "wt")).use { it.write(text.toByteArray()) }
        }
    }
    val restore = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) task("Backup importado. Registros com o mesmo identificador foram atualizados.") {
            Backend.call(context, "restore", readBackup(context, uri))
            ReminderWorker.now(context)
        }
    }
    LaunchedEffect(Unit) {
        task { }
        ReminderWorker.now(context)
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text("Lembra", fontFamily = FontFamily.Serif, fontSize = 30.sp) },
            actions = { TextButton(onClick = { settings = true }) { Text("Opções") } }) },
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = { ExtendedFloatingActionButton(onClick = {
            if (!busy) { edited = null; editor = true }
        }) { Text("+  Aniversário") } }
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(horizontal = 20.dp)) {
            Text("Um nome. Uma data. Um carinho.", style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(20.dp))
            OutlinedTextField(value = query, onValueChange = { query = it },
                label = { Text("Buscar pessoa") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Spacer(Modifier.height(20.dp))
            Text("PRÓXIMOS ANIVERSÁRIOS · ${people.size}", style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.primary)
            if (busy) LinearProgressIndicator(Modifier.fillMaxWidth().padding(top = 12.dp))
            val visible = people.filter { it.name.contains(query, ignoreCase = true) }
            if (visible.isEmpty() && !busy) {
                Column(Modifier.padding(top = 48.dp)) {
                    Text(if (people.isEmpty()) "Tem alguém para lembrar?" else "Nenhum nome encontrado.",
                        style = MaterialTheme.typography.headlineSmall, fontFamily = FontFamily.Serif)
                    Spacer(Modifier.height(12.dp))
                    Text("Cadastre só o nome e o dia/mês. O resto fica por nossa conta.")
                }
            }
            LazyColumn(contentPadding = PaddingValues(top = 16.dp, bottom = 100.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                items(visible, key = { it.id }) { person ->
                    ElevatedCard(onClick = { if (!busy) { edited = person; editor = true } },
                        modifier = Modifier.fillMaxWidth()) {
                        Row(Modifier.padding(18.dp), horizontalArrangement = Arrangement.spacedBy(16.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Surface(color = MaterialTheme.colorScheme.secondaryContainer,
                                shape = MaterialTheme.shapes.medium) {
                                Text(String.format(Locale.ROOT, "%02d/%02d", person.day, person.month),
                                    Modifier.padding(12.dp), fontWeight = FontWeight.Bold)
                            }
                            Column(Modifier.weight(1f)) {
                                Text(person.name, style = MaterialTheme.typography.titleMedium)
                                Text(when (person.days) { 0 -> "É hoje!"; 1 -> "Amanhã"; else -> "Em ${person.days} dias" },
                                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            // Abrir as dicas não disputa nada com a sincronização: funciona sempre.
                            IconButton(onClick = { gift = person }) {
                                Icon(painterResource(R.drawable.ic_gift),
                                    contentDescription = "Ideias de presente para ${person.name}",
                                    tint = MaterialTheme.colorScheme.primary)
                            }
                        }
                    }
                }
            }
        }
    }
    gift?.let { person -> GiftSheet(person, onDismiss = { gift = null }) }
    if (editor) PersonEditor(edited, onDismiss = { editor = false }, onSave = { name, day, month ->
        val personId = edited?.id ?: ""
        editor = false
        task("Aniversário salvo.") {
            Backend.call(context, "save", personId, name, day, month)
            ReminderWorker.now(context)
        }
    }, onDelete = { delete = edited; editor = false })
    delete?.let { person ->
        AlertDialog(onDismissRequest = { delete = null }, title = { Text("Excluir ${person.name}?") },
            text = { Text("O evento gerenciado na agenda conectada também será removido na próxima sincronização.") },
            confirmButton = { TextButton(onClick = {
                delete = null
                task("Aniversário excluído.") { Backend.call(context, "delete", person.id); ReminderWorker.now(context) }
            }) { Text("Excluir") } }, dismissButton = { TextButton(onClick = { delete = null }) { Text("Cancelar") } })
    }
    if (settings) AlertDialog(onDismissRequest = { settings = false }, title = { Text("Conexões e dados") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Lembretes locais", style = MaterialTheme.typography.titleMedium)
                Text("Verificamos os aniversários após as 9h. Economia de bateria pode atrasar o aviso; não é um alarme de horário exato.")
                TextButton(onClick = {
                    if (Build.VERSION.SDK_INT >= 33) notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
                    else {
                        context.startActivity(Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                            .putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, context.packageName))
                    }
                }) { Text("Permitir notificações") }
                HorizontalDivider()
                Text("Agenda do aparelho", style = MaterialTheme.typography.titleMedium)
                Text(calendarLabel ?: "Nenhuma agenda conectada.")
                Text("Ao conectar, o Lembra cria eventos anuais e mantém seus próprios eventos atualizados. Edições devem ser feitas aqui. A conta escolhida cuida da sincronização com Google, Samsung ou outro serviço.")
                if (calendarLabel == null) TextButton(onClick = {
                    if (CalendarSync.permitted(context)) chooseCalendar()
                    else permissions.launch(arrayOf(Manifest.permission.READ_CALENDAR, Manifest.permission.WRITE_CALENDAR))
                }) { Text("Escolher agenda") }
                else {
                    TextButton(enabled = !busy, onClick = { task("Eventos atualizados na agenda do aparelho.") { CalendarSync.sync(context) } }) { Text("Sincronizar agora") }
                    TextButton(onClick = { CalendarSync.disconnect(context); calendarLabel = null }) { Text("Desconectar (manter eventos)") }
                }
                CalendarSync.preferences(context).getString("last_error", null)?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                HorizontalDivider()
                Text("Seus dados", style = MaterialTheme.typography.titleMedium)
                TextButton(onClick = { backup.launch("lembra-${LocalDate.now()}.json") }) { Text("Salvar backup") }
                Text("Importar mescla os registros e atualiza os de mesmo identificador. Salve um backup antes de importar.")
                TextButton(onClick = { restore.launch(arrayOf("application/json", "text/plain", "application/octet-stream")) }) { Text("Importar backup") }
                TextButton(onClick = { export.launch("aniversarios.ics") }) { Text("Exportar ICS") }
                HorizontalDivider()
                Text("Lembra $version · Software livre GPLv3. Seus dados ficam no aparelho; só são enviados à agenda quando você conecta. Sem anúncios ou telemetria.")
                TextButton(onClick = { context.startActivity(Intent(Intent.ACTION_VIEW,
                    Uri.parse("https://github.com/luskaedivinsky/lembra"))) }) { Text("Código e manifesto") }
            }
        }, confirmButton = { TextButton(onClick = { settings = false }) { Text("Fechar") } })
    calendars?.let { available ->
        AlertDialog(onDismissRequest = { calendars = null }, title = { Text("Escolha uma agenda") },
            text = { Column(Modifier.verticalScroll(rememberScrollState())) {
                if (available.isEmpty()) Text("Nenhuma agenda com permissão de escrita. Adicione uma conta nas configurações do Android e abra o aplicativo de agenda primeiro.")
                available.forEach { calendar ->
                    Text(calendar.label, Modifier.fillMaxWidth().clickable {
                        calendars = null
                        task("Agenda conectada.") { CalendarSync.connect(context, calendar); CalendarSync.sync(context) }
                    }.padding(vertical = 16.dp))
                }
            } }, confirmButton = { TextButton(onClick = { calendars = null }) { Text("Cancelar") } })
    }
}

@Composable
private fun PersonEditor(person: Person?, onDismiss: () -> Unit,
                         onSave: (String, Int, Int) -> Unit, onDelete: () -> Unit) {
    var name by rememberSaveable { mutableStateOf(person?.name ?: "") }
    var day by rememberSaveable { mutableStateOf(person?.day?.toString() ?: "") }
    var month by rememberSaveable { mutableStateOf(person?.month?.toString() ?: "") }
    var error by remember { mutableStateOf<String?>(null) }
    AlertDialog(onDismissRequest = onDismiss, title = { Text(if (person == null) "Novo aniversário" else "Editar aniversário") },
        text = { Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedTextField(value = name, onValueChange = { name = it.take(200) }, label = { Text("Nome") }, singleLine = true)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                OutlinedTextField(value = day, onValueChange = { day = it.filter(Char::isDigit).take(2) },
                    label = { Text("Dia") }, modifier = Modifier.weight(1f), singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                OutlinedTextField(value = month, onValueChange = { month = it.filter(Char::isDigit).take(2) },
                    label = { Text("Mês") }, modifier = Modifier.weight(1f), singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
            }
            Text("Sem ano de nascimento. Para 29/02, lembramos em 28/02 nos anos comuns.")
            error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            if (person != null) TextButton(onClick = onDelete) { Text("Excluir aniversário") }
        } }, confirmButton = { TextButton(onClick = {
            val d = day.toIntOrNull()
            val m = month.toIntOrNull()
            if (name.isBlank() || name.any { it.code < 32 } || d == null || m == null ||
                runCatching { LocalDate.of(2000, m, d) }.isFailure) error = "Confira o nome e uma data válida."
            else onSave(name.trim(), d, m)
        }) { Text("Salvar") } }, dismissButton = { TextButton(onClick = onDismiss) { Text("Cancelar") } })
}

/** Dicas de presente: mesmo gerador do desktop, rodando no Python embutido, sem rede. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun GiftSheet(person: Person, onDismiss: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var profile by remember { mutableStateOf<GiftProfile?>(null) }
    var gender by remember { mutableStateOf("") }
    var relation by remember { mutableStateOf("") }
    var budget by remember { mutableStateOf("") }
    var suggested by remember { mutableStateOf(false) }
    var ideas by remember { mutableStateOf<GiftIdeas?>(null) }
    var notice by remember { mutableStateOf<String?>(null) }

    fun draw(save: Boolean) {
        scope.launch {
            try {
                ideas = withContext(Dispatchers.IO) {
                    Backend.giftIdeas(context, person.id, gender, relation, budget, save)
                }
                notice = null
            } catch (_: Exception) { notice = "Não foi possível sortear agora. Tente de novo." }
        }
    }
    LaunchedEffect(person.id) {
        try {
            val loaded = withContext(Dispatchers.IO) { Backend.giftProfile(context, person.id) }
            gender = loaded.gender; relation = loaded.relation; budget = loaded.budget
            suggested = loaded.suggested
            profile = loaded
            draw(false)
        } catch (_: Exception) { notice = "Não foi possível abrir as ideias para esta pessoa." }
    }

    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp)
            .padding(bottom = 32.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Ideias de presente", style = MaterialTheme.typography.headlineSmall,
                fontFamily = FontFamily.Serif)
            Text(person.name, color = MaterialTheme.colorScheme.onSurfaceVariant)
            val loaded = profile
            if (loaded == null) LinearProgressIndicator(Modifier.fillMaxWidth())
            else {
                GiftChoices("Tratamento", loaded.genders, gender) {
                    gender = it; suggested = false; draw(true)
                }
                if (suggested) Text("Sugerido pelo nome. Pode mudar.",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                GiftChoices("Relação", loaded.relations, relation) { relation = it; draw(true) }
                GiftChoices("Quanto gastar", loaded.budgets, budget) { budget = it; draw(true) }
            }
            ideas?.let { result ->
                Text("PRESENTES", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary)
                result.gifts.forEach { IdeaCard(it) }
                Text("PARA TORNAR O DIA ESPECIAL", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary)
                IdeaCard(result.moment)
                Text("MENSAGEM", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary)
                Surface(color = MaterialTheme.colorScheme.secondaryContainer,
                    shape = MaterialTheme.shapes.medium, modifier = Modifier.fillMaxWidth()) {
                    Text(result.message, Modifier.padding(16.dp))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = {
                        context.getSystemService(ClipboardManager::class.java)
                            .setPrimaryClip(ClipData.newPlainText("Mensagem de aniversário", result.message))
                        notice = "Mensagem copiada."
                    }) { Text("Copiar") }
                    TextButton(onClick = {
                        val send = Intent(Intent.ACTION_SEND).setType("text/plain")
                            .putExtra(Intent.EXTRA_TEXT, result.message)
                        context.startActivity(Intent.createChooser(send, "Enviar mensagem"))
                    }) { Text("Compartilhar") }
                }
                Button(onClick = { draw(false) }, modifier = Modifier.align(Alignment.CenterHorizontally)) {
                    Text("Sortear outras ideias")
                }
            }
            notice?.let { Text(it, color = MaterialTheme.colorScheme.primary) }
            Text("As ideias são geradas no aparelho. Nenhum nome é enviado para a internet.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun GiftChoices(label: String, options: List<Pair<String, String>>, selected: String,
                        onSelect: (String) -> Unit) {
    Text(label, style = MaterialTheme.typography.titleSmall)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEach { (key, text) ->
            FilterChip(selected = key == selected, onClick = { if (key != selected) onSelect(key) },
                label = { Text(text) })
        }
    }
}

@Composable
private fun IdeaCard(idea: GiftIdea) {
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(idea.title, style = MaterialTheme.typography.titleSmall)
            Text(idea.detail, style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
