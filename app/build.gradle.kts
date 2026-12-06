import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
}

val releaseSigningFile = rootProject.file(".signing/release.properties")
val releaseSigning = Properties().apply {
    if (releaseSigningFile.isFile) releaseSigningFile.inputStream().use { load(it) }
}

android {
    namespace = "com.example.dongyangmenu"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.example.dongyangmenu"
        minSdk = 34
        targetSdk = 36
        versionCode = 3
        versionName = "1.1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    signingConfigs {
        if (releaseSigningFile.isFile) {
            create("campusRelease") {
                fun required(name: String) = requireNotNull(releaseSigning.getProperty(name)) {
                    "Missing release signing property: $name"
                }
                storeFile = rootProject.file(required("storeFile"))
                storePassword = required("storePassword")
                keyAlias = required("keyAlias")
                keyPassword = required("keyPassword")
            }
        }
    }
    buildTypes {
        debug {
            val apiUrl = providers.gradleProperty("campusApiBaseUrl")
                .orElse("https://dongyangmenu-2026.azurewebsites.net/").get()
            require(apiUrl.matches(Regex("https://[a-zA-Z0-9.:-]+/|http://127\\.0\\.0\\.1:[0-9]+/")))
            buildConfigField("String", "API_BASE_URL", "\"$apiUrl\"")
        }
        release {
            isDebuggable = false
            if (releaseSigningFile.isFile) signingConfig = signingConfigs.getByName("campusRelease")
            buildConfigField("String", "API_BASE_URL", "\"https://dongyangmenu-2026.azurewebsites.net/\"")
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    buildFeatures {
        viewBinding = true
        buildConfig = true
    }
    sourceSets.getByName("main").assets.srcDir(rootProject.file("server/legal"))
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    kotlinOptions {
        jvmTarget = "1.8"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.activity:activity:1.9.2")


    implementation(libs.material)

    implementation(libs.androidx.constraintlayout)
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    implementation("com.squareup.retrofit2:retrofit:3.0.0")
    implementation("com.squareup.retrofit2:converter-gson:3.0.0")
    implementation("com.google.code.gson:gson:2.14.0")

}

tasks.register("exportReleaseDependencies") {
    notCompatibleWithConfigurationCache("Export resolves the actual release artifacts")
    val inventory = layout.buildDirectory.file("reports/open-source/release-dependencies.json")
    inputs.files(configurations.getByName("releaseRuntimeClasspath"))
    outputs.file(inventory)
    doLast {
        val rows = configurations.getByName("releaseRuntimeClasspath").resolvedConfiguration.resolvedArtifacts
            .map { artifact ->
                val id = artifact.moduleVersion.id
                mapOf("group" to id.group, "name" to id.name, "version" to id.version,
                    "file" to artifact.file.absolutePath)
            }.sortedBy { "${it["group"]}:${it["name"]}:${it["version"]}" }
        inventory.get().asFile.apply {
            parentFile.mkdirs()
            writeText(groovy.json.JsonOutput.prettyPrint(groovy.json.JsonOutput.toJson(rows)))
        }
    }
}
