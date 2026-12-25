package io.github.brainage04.androidapptemplate.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.text.input.TextFieldLineLimits
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import io.github.brainage04.androidapptemplate.resources.Res
import io.github.brainage04.androidapptemplate.resources.add
import io.github.brainage04.androidapptemplate.resources.add_item
import io.github.brainage04.androidapptemplate.resources.app_name
import io.github.brainage04.androidapptemplate.resources.cancel
import io.github.brainage04.androidapptemplate.resources.home_empty_body
import io.github.brainage04.androidapptemplate.resources.home_empty_title
import io.github.brainage04.androidapptemplate.resources.home_subtitle
import io.github.brainage04.androidapptemplate.resources.item_name
import io.github.brainage04.androidapptemplate.ui.components.EmptyState
import io.github.brainage04.androidapptemplate.ui.components.ListRow
import io.github.brainage04.androidapptemplate.ui.components.PageHeader
import io.github.brainage04.androidapptemplate.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

/** [tagPrefix] starts every automation id. On Android it is the last segment of the application id. */
@Composable
fun App(tagPrefix: String) {
    AppTheme {
        CompositionLocalProvider(LocalUiTagPrefix provides tagPrefix) {
            Scaffold(modifier = Modifier.fillMaxSize().exposeTags()) { innerPadding ->
                HomeScreen(Modifier.padding(innerPadding))
            }
        }
    }
}

@Composable
private fun HomeScreen(modifier: Modifier) {
    var items by rememberSaveable { mutableStateOf(listOf<String>()) }
    var isAdding by rememberSaveable { mutableStateOf(false) }
    Column(modifier.fillMaxSize()) {
        PageHeader(title = stringResource(Res.string.app_name), subtitle = stringResource(Res.string.home_subtitle)) {
            if (items.isNotEmpty()) {
                TextButton(onClick = { isAdding = true }, modifier = Modifier.uiTag("home", "add")) { Text(stringResource(Res.string.add_item)) }
            }
        }
        if (items.isEmpty()) {
            EmptyState(
                title = stringResource(Res.string.home_empty_title),
                body = stringResource(Res.string.home_empty_body),
                screen = "home",
                actionLabel = stringResource(Res.string.add_item),
                onAction = { isAdding = true },
            )
        } else {
            LazyColumn(Modifier.fillMaxSize()) {
                itemsIndexed(items) { index, item -> ListRow(headline = item, screen = "home", id = index.toString()) }
            }
        }
    }
    if (isAdding) {
        AddItemDialog(
            onAdd = { name ->
                items = items + name
                isAdding = false
            },
            onDismiss = { isAdding = false },
        )
    }
}

@Composable
private fun AddItemDialog(onAdd: (String) -> Unit, onDismiss: () -> Unit) {
    val name = rememberTextFieldState()
    AlertDialog(
        modifier = Modifier.exposeTags(),
        onDismissRequest = onDismiss,
        title = { Text(stringResource(Res.string.add_item)) },
        text = {
            OutlinedTextField(
                state = name,
                label = { Text(stringResource(Res.string.item_name)) },
                lineLimits = TextFieldLineLimits.SingleLine,
                modifier = Modifier.uiTag("home", "field", "name"),
            )
        },
        confirmButton = {
            TextButton(onClick = { onAdd(name.text.trim().toString()) }, enabled = name.text.isNotBlank(), modifier = Modifier.uiTag("home", "add-confirm")) {
                Text(stringResource(Res.string.add))
            }
        },
        dismissButton = { TextButton(onClick = onDismiss, modifier = Modifier.uiTag("home", "add-cancel")) { Text(stringResource(Res.string.cancel)) } },
    )
}
