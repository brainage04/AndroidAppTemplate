import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.androidx.baseline.profile)
    alias(libs.plugins.compose.compiler)
}

// create-app.py writes `.signing/`, which git ignores. A build without it uses the machine's own debug key, and Android
// refuses that as an update to the installed app.
val signing = rootProject.file(".signing/signing.properties")
    .takeIf { it.isFile }
    ?.let { file -> Properties().apply { file.inputStream().use(::load) } }

android {
    namespace = "io.github.brainage04.androidapptemplate"
    compileSdk { version = release(37) { minorApiLevel = 1 } }

    defaultConfig {
        applicationId = "io.github.brainage04.androidapptemplate"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    signingConfigs {
        if (signing != null) {
            create("project") {
                storeFile = rootProject.file(".signing/${signing.getProperty("storeFile")}")
                storePassword = signing.getProperty("storePassword")
                keyAlias = signing.getProperty("keyAlias")
                keyPassword = signing.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        debug {
            if (signing != null) signingConfig = signingConfigs.getByName("project")
        }
        release {
            if (signing != null) signingConfig = signingConfigs.getByName("project")
            isMinifyEnabled = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    testOptions {
        unitTests.isIncludeAndroidResources = true
    }
    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

kotlin {
    jvmToolchain(17)
}

baselineProfile {
    automaticGenerationDuringBuild = false
    dexLayoutOptimization = true
    mergeIntoMain = true
    saveInSrc = true
}

val checkLauncherIcon = tasks.register<Exec>("checkLauncherIcon") {
    description = "Fails until the app has a launcher icon of its own with a themed version."
    commandLine("python3", rootProject.file("check-launcher-icon.py"))
    // Only the template has create-app.py, and only the template may keep the placeholder icon.
    val isTemplate = rootProject.file("create-app.py").exists()
    onlyIf { !isTemplate }
}
tasks.named("check") { dependsOn(checkLauncherIcon) }

val checkTypedText = tasks.register<Exec>("checkTypedText") {
    description = "Fails when a text field would lose what was typed."
    commandLine("python3", rootProject.file("check-typed-text.py"))
}
tasks.named("preBuild") { dependsOn(checkTypedText) }

dependencies {
    implementation(project(":shared"))
    implementation(libs.androidx.activity.compose)
    implementation(libs.compose.runtime)
    implementation(libs.compose.ui)
    implementation(libs.androidx.profileinstaller)

    debugImplementation(libs.androidx.compose.ui.test.manifest)
    testImplementation(libs.compose.material3)
    testImplementation(libs.compose.ui.test.junit4)
    testImplementation(libs.junit)
    testImplementation(libs.robolectric)
    baselineProfile(project(":baselineprofile"))
}
