# SkillSim ProGuard rules
# Keep OpenCV classes (loaded via JNI)
-keep class org.opencv.** { *; }
-keep class com.skillsim.data.** { *; }   # Room entities and DAOs
