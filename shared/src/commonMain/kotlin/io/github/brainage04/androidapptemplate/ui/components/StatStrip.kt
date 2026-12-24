package io.github.brainage04.androidapptemplate.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import io.github.brainage04.androidapptemplate.ui.theme.UiTheme

data class Stat(val label: String, val value: String)

/** A row of equal-width figures (a count, a total, a rate) that reads as "value label" to a screen reader. */
@Composable
fun StatStrip(stats: List<Stat>, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = UiTheme.spacing.lg),
        shape = UiTheme.shapes.card,
        color = MaterialTheme.colorScheme.surfaceContainer,
    ) {
        Row(
            modifier = Modifier.padding(vertical = UiTheme.spacing.md),
            horizontalArrangement = Arrangement.spacedBy(UiTheme.spacing.sm),
        ) {
            stats.forEach { stat ->
                Column(
                    modifier = Modifier
                        .weight(1f)
                        .semantics(mergeDescendants = true) { contentDescription = "${stat.value} ${stat.label}" },
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text(stat.value, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
                    Text(
                        stat.label,
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        textAlign = TextAlign.Center,
                    )
                }
            }
        }
    }
}
