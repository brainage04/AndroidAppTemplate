package io.github.brainage04.androidapptemplate.ui.components

import androidx.compose.foundation.LocalIndication
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextOverflow
import io.github.brainage04.androidapptemplate.ui.theme.UiTheme
import io.github.brainage04.androidapptemplate.ui.theme.pressScale
import io.github.brainage04.androidapptemplate.ui.uiTag

/** A list row: optional leading and trailing slots around a headline and supporting line, at least 56 dp tall. */
@Composable
fun ListRow(
    headline: String,
    screen: String,
    id: String,
    modifier: Modifier = Modifier,
    supporting: String? = null,
    leading: @Composable (() -> Unit)? = null,
    trailing: @Composable (() -> Unit)? = null,
    onClick: (() -> Unit)? = null,
) {
    val source = remember { MutableInteractionSource() }
    val base = modifier
        .fillMaxWidth()
        .heightIn(min = UiTheme.sizes.listRowMinHeight)
        .uiTag(screen, "row", id)
    val rowModifier = if (onClick == null) {
        base
    } else {
        base.pressScale(source).clickable(interactionSource = source, indication = LocalIndication.current, onClick = onClick)
    }
    Row(
        modifier = rowModifier.padding(horizontal = UiTheme.spacing.lg, vertical = UiTheme.spacing.sm),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(UiTheme.spacing.md),
    ) {
        leading?.invoke()
        Column(Modifier.weight(1f)) {
            Text(headline, style = MaterialTheme.typography.bodyLarge, maxLines = 1, overflow = TextOverflow.Ellipsis)
            if (supporting != null) {
                Text(
                    supporting,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        trailing?.invoke()
    }
}
