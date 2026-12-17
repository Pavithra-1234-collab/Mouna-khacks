
#include <Arduino.h>
#include <math.h>

// =============================================
// MOUNA CIVIC - COMPLETE SENSOR SIMULATION
// BOARD: ARDUINO UNO
// NO PHYSICAL SENSORS REQUIRED
// =============================================

// OUTPUT_MODE:
// 1 = Arduino Serial Plotter
// 0 = Arduino Serial Monitor with GPS coordinates

#define OUTPUT_MODE 1

// =============================================
// SAMPLE GPS COORDINATES (CHENNAI)
// =============================================

const float GPS_LATITUDE  = 13.082700;
const float GPS_LONGITUDE = 80.270700;

// =============================================
// TIMING CONFIGURATION
// =============================================

const unsigned long NORMAL_DURATION = 5000;
const unsigned long SAMPLE_INTERVAL = 50;

unsigned long startTime = 0;
unsigned long previousTime = 0;

// =============================================
// HELPER FUNCTIONS
// =============================================

float addNoise(float amplitude) {
  return random(-1000, 1001) / 1000.0 * amplitude;
}

float clamp01(float value) {
  return constrain(value, 0.0, 1.0);
}

// =============================================
// SETUP
// =============================================

void setup() {

  Serial.begin(115200);

  randomSeed(analogRead(A0));

  startTime = millis();

#if OUTPUT_MODE == 0

  Serial.println("==================================");
  Serial.println("       MOUNA CIVIC SYSTEM         ");
  Serial.println("       SENSOR SIMULATION          ");
  Serial.println("==================================");

  Serial.print("GPS LATITUDE: ");
  Serial.println(GPS_LATITUDE, 6);

  Serial.print("GPS LONGITUDE: ");
  Serial.println(GPS_LONGITUDE, 6);

  Serial.println("----------------------------------");

#endif

}

// =============================================
// MAIN LOOP
// =============================================

void loop() {

  unsigned long currentTime = millis();

  if (currentTime - previousTime < SAMPLE_INTERVAL) {
    return;
  }

  previousTime = currentTime;

  unsigned long elapsed = currentTime - startTime;

  // First 5 seconds = NORMAL
  // After 5 seconds = ABNORMAL

  bool abnormal = elapsed >= NORMAL_DURATION;

  float t = elapsed / 1000.0;

  float eventTime =
      (elapsed - NORMAL_DURATION) / 1000.0;


  // ===========================================
  // 1. FOUR SIMULATED RADAR FEATURE VALUES
  // NORMAL = SLOW SIGNAL
  // ABNORMAL = FAST CONTINUOUS SIGNAL
  // ===========================================

  float radar1, radar2, radar3, radar4;

  if (!abnormal) {

    radar1 = 0.15 + 0.025 * sin(2 * PI * 0.12 * t);

    radar2 = 0.30 + 0.025 * sin(2 * PI * 0.15 * t);

    radar3 = 0.45 + 0.025 * sin(2 * PI * 0.10 * t);

    radar4 = 0.70 + 0.025 * sin(2 * PI * 0.13 * t);

  } else {

    radar1 = 0.50 + 0.42 * sin(2 * PI * 2.0 * eventTime);

    radar2 = 0.50 + 0.40 * sin(2 * PI * 2.6 * eventTime);

    radar3 = 0.50 + 0.43 * sin(2 * PI * 3.2 * eventTime);

    radar4 = 0.50 + 0.40 * sin(2 * PI * 3.8 * eventTime);

  }

  radar1 = clamp01(radar1);
  radar2 = clamp01(radar2);
  radar3 = clamp01(radar3);
  radar4 = clamp01(radar4);


  // ===========================================
  // 2. SIMULATED GPS
  // ===========================================

  float latitude = GPS_LATITUDE;
  float longitude = GPS_LONGITUDE;


  // ===========================================
  // 3. SIMULATED LORA TRANSMISSION
  //
  // 1,1,1 = MESSAGE TRANSMITTING
  // 0,0,0 = IDLE
  // ===========================================

  int lora1 = 0;
  int lora2 = 0;
  int lora3 = 0;

  if (abnormal) {

    unsigned long abnormalTime =
        elapsed - NORMAL_DURATION;

    bool transmitting =
        (abnormalTime % 3000) < 350;

    if (transmitting) {

      lora1 = 1;
      lora2 = 1;
      lora3 = 1;

    }
  }


  // ===========================================
  // 4. SIMULATED MPU6050
  // ACCELEROMETER X, Y, Z IN g
  // ===========================================

  float accelX, accelY, accelZ;

  if (!abnormal) {

    accelX = 0.02 * sin(2 * PI * 0.15 * t);

    accelY = 0.02 * sin(2 * PI * 0.12 * t);

    accelZ = 1.0 + 0.02 * sin(2 * PI * 0.10 * t);

  } else {

    accelX = 1.2 * sin(2 * PI * 3.0 * eventTime);

    accelY = 1.0 * sin(2 * PI * 4.0 * eventTime);

    accelZ = 1.0 + 0.65 * sin(2 * PI * 3.5 * eventTime);

  }

  accelX += addNoise(0.005);
  accelY += addNoise(0.005);
  accelZ += addNoise(0.005);


  // ===========================================
  // 5. EVENT STATUS
  // ===========================================

  int eventState = abnormal ? 1 : 0;


  // ===========================================
  // 6. SERIAL PLOTTER OUTPUT
  // ===========================================

#if OUTPUT_MODE == 1

  Serial.print("RADAR_1:");
  Serial.print(radar1, 3);

  Serial.print("\tRADAR_2:");
  Serial.print(radar2, 3);

  Serial.print("\tRADAR_3:");
  Serial.print(radar3, 3);

  Serial.print("\tRADAR_4:");
  Serial.print(radar4, 3);

  Serial.print("\tLORA_1:");
  Serial.print(lora1);

  Serial.print("\tLORA_2:");
  Serial.print(lora2);

  Serial.print("\tLORA_3:");
  Serial.print(lora3);

  Serial.print("\tMPU_X:");
  Serial.print(accelX, 3);

  Serial.print("\tMPU_Y:");
  Serial.print(accelY, 3);

  Serial.print("\tMPU_Z:");
  Serial.print(accelZ, 3);

  Serial.print("\tEVENT:");
  Serial.println(eventState);


#else

  // =========================================
  // SERIAL MONITOR OUTPUT
  // INCLUDES GPS COORDINATES
  // =========================================

  Serial.print("TIME:");
  Serial.print(elapsed);

  Serial.print(" ms | STATUS:");
  Serial.print(eventState == 0 ? "NORMAL" : "ABNORMAL");

  Serial.print(" | RADAR:[");

  Serial.print(radar1, 3);
  Serial.print(",");
  Serial.print(radar2, 3);
  Serial.print(",");
  Serial.print(radar3, 3);
  Serial.print(",");
  Serial.print(radar4, 3);

  Serial.print("] | GPS:[");

  Serial.print(latitude, 6);
  Serial.print(",");
  Serial.print(longitude, 6);

  Serial.print("] | LORA:[");

  Serial.print(lora1);
  Serial.print(",");
  Serial.print(lora2);
  Serial.print(",");
  Serial.print(lora3);

  Serial.print("] | MPU6050:[");

  Serial.print(accelX, 3);
  Serial.print(",");
  Serial.print(accelY, 3);
  Serial.print(",");
  Serial.print(accelZ, 3);

  Serial.println("]");

#endif

}
