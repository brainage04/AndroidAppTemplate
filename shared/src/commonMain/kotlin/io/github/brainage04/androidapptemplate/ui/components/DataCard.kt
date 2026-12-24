package io.github.brainage04.androidapptemplate.ui.components

import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import io.github.brainage04.androidapptemplate.ui.theme.UiTheme
import io.github.brainage04.androidapptemplate.ui.theme.pressScale
import io.github.brainage04.androidapptemplate.ui.uiTag

/** A titled card. With [onClick] the whole card is one tagged touch target that scales on press. */
@Composable
fun DataCard(
    title: String,
    screen: String,
    modifier: Modifier = Modifier,
    id: String? = null,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit,
) {
    val colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer)
    val body: @Composable ColumnScope.() -> Unit = {
        Column(Modifier.padding(UiTheme.spacing.lg)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            content()
        }
    }
    val cardModifier = modifier.fillMaxWidth().padding(horizontal = UiTheme.spacing.lg)
    if (onClick == null) {
        Card(modifier = cardModifier, shape = UiTheme.shapes.card, colors = colors, content = body)
    } else {
        val source = remember { MutableInteractionSource() }
        Card(
            onClick = onClick,
            modifier = cardModifier.pressScale(source).uiTag(screen, "card", id),
            shape = UiTheme.shapes.card,
            colors = colors,
            interactionSource = source,
            content = body,
        )
    }
}
