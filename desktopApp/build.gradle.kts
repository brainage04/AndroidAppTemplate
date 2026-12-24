import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.jetbrains.compose.desktop.application.dsl.TargetFormat

plugins {
    alias(libs.plugins.kotlin.jvm)
    alias(libs.plugins.compose.multiplatform)
    alias(libs.plugins.compose.compiler)
}

kotlin {
    jvmToolchain(17)
}

dependencies {
    implementation(project(":shared"))
    implementation(compose.desktop.currentOs)
}

val installerIcons by tasks.registering {
    description = "Wraps the window icon in the formats Windows and macOS installers take."
    val png = layout.projectDirectory.file("src/main/resources/icon.png").asFile
    val folder = layout.buildDirectory.dir("icons")
    inputs.file(png)
    outputs.dir(folder)
    doLast {
        val picture = png.readBytes()
        val dimensions = ByteBuffer.wrap(picture.copyOfRange(16, 24))
        check(picture.decodeToString(1, 4) == "PNG" && dimensions.getInt() == 256 && dimensions.getInt() == 256) { "$png is not a PNG of 256 x 256 pixels" }
        // One 32-bit picture. A width and height of 0 stand for 256: https://learn.microsoft.com/en-us/previous-versions/ms997538(v=msdn.10)
        val ico = ByteBuffer.allocate(22 + picture.size).order(ByteOrder.LITTLE_ENDIAN)
            .putShort(0).putShort(1).putShort(1)
            .put(0).put(0).put(0).put(0).putShort(1).putShort(32).putInt(picture.size).putInt(22)
            .put(picture)
        val icns = ByteBuffer.allocate(16 + picture.size)
            .put("icns".toByteArray()).putInt(16 + picture.size)
            .put("ic08".toByteArray()).putInt(8 + picture.size)
            .put(picture)
        folder.get().file("icon.ico").asFile.writeBytes(ico.array())
        folder.get().file("icon.icns").asFile.writeBytes(icns.array())
    }
}

compose.desktop {
    application {
        mainClass = "io.github.brainage04.androidapptemplate.MainKt"
        nativeDistributions {
            targetFormats(TargetFormat.AppImage, TargetFormat.Dmg, TargetFormat.Msi)
            packageName = "AndroidAppTemplate"
            packageVersion = "1.0.0"
            linux { iconFile = layout.projectDirectory.file("src/main/resources/icon.png") }
            macOS { iconFile = layout.file(installerIcons.map { it.outputs.files.singleFile.resolve("icon.icns") }) }
            windows { iconFile = layout.file(installerIcons.map { it.outputs.files.singleFile.resolve("icon.ico") }) }
        }
    }
}
