package io.github.brainage04.androidapptemplate.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import io.github.brainage04.androidapptemplate.resources.Res
import io.github.brainage04.androidapptemplate.resources.app_name
import io.github.brainage04.androidapptemplate.resources.home_empty_body
import io.github.brainage04.androidapptemplate.resources.home_empty_title
import io.github.brainage04.androidapptemplate.resources.home_subtitle
import io.github.brainage04.androidapptemplate.ui.components.EmptyState
import io.github.brainage04.androidapptemplate.ui.components.PageHeader
import io.github.brainage04.androidapptemplate.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

/** [tagPrefix] starts every automation id. On Android it is the last segment of the application id. */
@Composable
fun App(tagPrefix: String) {
    AppTheme {
        CompositionLocalProvider(LocalUiTagPrefix provides tagPrefix) {
            Scaffold(modifier = Modifier.fillMaxSize().exposeTags()) { innerPadding ->
                Column(modifier = Modifier.fillMaxSize().padding(innerPadding)) {
                    PageHeader(title = stringResource(Res.string.app_name), subtitle = stringResource(Res.string.home_subtitle))
                    EmptyState(
                        title = stringResource(Res.string.home_empty_title),
                        body = stringResource(Res.string.home_empty_body),
                        screen = "home",
                    )
                }
            }
        }
    }
}
