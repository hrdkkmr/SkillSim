package com.skillsim.data

import androidx.room.Database
import androidx.room.RoomDatabase

/**
 * Room database — entities and DAOs will be added in Phase 1/2.
 *
 * Schema version 1 (Phase 0 scaffold).
 */
@Database(
    entities = [], // TODO: add entities in Phase 1
    version = 1,
    exportSchema = true,
)
abstract class SkillSimDatabase : RoomDatabase() {
    // TODO: abstract fun strokeDao(): StrokeDao
    // TODO: abstract fun coverageDao(): CoverageDao
    // TODO: abstract fun profileDao(): ProfileDao
    // TODO: abstract fun sessionDao(): SessionDao
    // TODO: abstract fun sprayerProfileDao(): SprayerProfileDao
}
