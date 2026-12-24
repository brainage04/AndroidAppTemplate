package io.github.brainage04.androidapptemplate.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material.icons.outlined.Warning
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import io.github.brainage04.androidapptemplate.ui.theme.UiTheme
import io.github.brainage04.androidapptemplate.ui.uiTag

@Composable
private fun CentredState(modifier: Modifier, content: @Composable () -> Unit) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(UiTheme.spacing.xl),
        verticalArrangement = Arrangement.spacedBy(UiTheme.spacing.sm, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        content()
    }
}

/** Nothing to show yet: say why in plain words and offer the one action that changes it. */
@Composable
fun EmptyState(
    title: String,
    body: String,
    screen: String,
    modifier: Modifier = Modifier,
    icon: ImageVector = Icons.Outlined.Info,
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null,
) {
    CentredState(modifier) {
        Icon(icon, contentDescription = null, modifier = Modifier.size(UiTheme.sizes.stateIcon), tint = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(title, style = MaterialTheme.typography.titleMedium, textAlign = TextAlign.Center)
        Text(body, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center)
        if (actionLabel != null && onAction != null) {
            Button(onClick = onAction, modifier = Modifier.uiTag(screen, "empty-action")) { Text(actionLabel) }
        }
    }
}

/** Something failed: [message] says what happened in plain words and Try again repeats it. */
@Composable
fun ErrorState(
    message: String,
    onRetry: () -> Unit,
    screen: String,
    modifier: Modifier = Modifier,
) {
    CentredState(modifier) {
        Icon(Icons.Outlined.Warning, contentDescription = null, modifier = Modifier.size(UiTheme.sizes.stateIcon), tint = MaterialTheme.colorScheme.error)
        Text(message, style = MaterialTheme.typography.bodyLarge, textAlign = TextAlign.Center)
        Button(onClick = onRetry, modifier = Modifier.uiTag(screen, "retry")) { Text("Try again") }
    }
}

/** Work in progress: a spinner and what is being loaded. */
@Composable
fun LoadingState(
    label: String,
    modifier: Modifier = Modifier,
) {
    CentredState(modifier.semantics(mergeDescendants = true) { contentDescription = label }) {
        CircularProgressIndicator()
        Text(label, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}
