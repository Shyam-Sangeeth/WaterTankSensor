// Include Libraries
#include <Arduino.h>
#include <EEPROM.h>
#include <ArduinoJson.h>
#include <DHT.h>
// Defining Constants
#define FLOAT_SWITCH_PIN 3
#define DRY_RUN_PIN 5
#define RESET_PIN 4
#define DHTPIN 6
#define FLOW_SENSOR_PIN 2
#define WATER_LEVEL_SENSOR_PIN A0
#define EEPROM_MODE 0
#define WATER_EEPROM 1
#define LEVEL_LOW_EEPROM 5
#define LEVEL_HIGH_EEPROM 9
#define MODE_AUTO 100
#define MODE_QUEUE 102
#define FLOW_SENSOR_CALIBRATION_FACTOR 0.45 // pulses per second for 1 L/min
#define WATER_LEVEL_SENSOR_LOW 0.40         // the sensor's voltage with the tank empty, until one is set in Home Assistant
#define WATER_LEVEL_SENSOR_HIGH 0.69        // and full
#define MIN_LEVEL_RANGE 0.10                // least volts between empty and full: anything closer is a mistake
#define REFERENCE_VOLTAGE 5.0
#define ADC_RESOLUTION 1023
#define READINGS 10                    // one a second; a line is sent after each full round
#define LEVEL_SAMPLES 16               // measurements in one level reading, to even out noise
#define TANK_CHANGE_DELAY 2000UL       // least time between a line and one sent for the float switch, in ms
#define SAVE_EVERY_LITRES 50.0         // while water is flowing
#define SAVE_AFTER_STOP_LITRES 1.0     // least amount worth saving once the flow has stopped
#define SAVE_AFTER_STOP_DELAY 60000UL  // how long the flow must have stopped, in ms
// Declaring Variables
volatile unsigned long pulseCount = 0; // changed by an interrupt: read it with readPulses()
unsigned int levelReadings[READINGS];  // the last ten seconds
unsigned int flowReadings[READINGS];
byte readingIndex = 0;
unsigned long lastReadingTime = 0;
unsigned long lastReadingPulses = 0;
unsigned long lastFlowTime = 0;        // when water last flowed
// The total is the amount in EEPROM plus the pulses since it was saved. Adding every second to one large float
// would round each step, and the total would drift by several percent after some 100,000 L
float savedWater = 0;
unsigned long savedPulses = 0;
float levelLow = WATER_LEVEL_SENSOR_LOW;   // the calibration in use, in volts
float levelHigh = WATER_LEVEL_SENSOR_HIGH;
bool sendLine = true;
bool sentTankFull = false;
unsigned long lastSentTime = 0;
// Creating Objects
DHT dht(DHTPIN, DHT22);
// Function Prototypes
void flowSensorISR();
void takeReadings();
void handleSerialCommands();
void sendSensorData();
unsigned long readPulses();
float litres(unsigned long);
float getTotalWater();
void saveTotalWater();
void resetTotalWater();
void saveTotalWaterIfNeeded();
unsigned int readLevel();
float getLevelVolts();
float getWaterLevel();
void loadCalibration();
bool isValidCalibration(float, float);
void setCalibration(float, float);
float getWaterFlow();
bool isTankFull();
bool isDryRun();
void reset();
float mapFloat(float, float, float, float, float);

void setup()
{
  Serial.begin(115200);
  Serial.setTimeout(100); // don't wait a whole second for the rest of a broken command
  dht.begin();
  pinMode(FLOAT_SWITCH_PIN, INPUT);
  pinMode(DRY_RUN_PIN, INPUT);
  digitalWrite(RESET_PIN, HIGH);
  pinMode(RESET_PIN, OUTPUT);
  pinMode(WATER_LEVEL_SENSOR_PIN, INPUT);
  pinMode(FLOW_SENSOR_PIN, INPUT);
  // Start in auto mode if no valid mode is stored
  byte mode = EEPROM.read(EEPROM_MODE);
  if (mode < MODE_AUTO || mode > MODE_QUEUE)
  {
    EEPROM.write(EEPROM_MODE, MODE_AUTO);
  }
  // A new EEPROM doesn't hold a number, so start from 0
  EEPROM.get(WATER_EEPROM, savedWater);
  if (isnan(savedWater) || isinf(savedWater) || savedWater < 0)
  {
    resetTotalWater();
  }
  loadCalibration();
  // Fill the level readings now, so the first line doesn't report an empty tank
  delay(200);
  for (byte i = 0; i < READINGS; i++)
  {
    levelReadings[i] = readLevel();
    delay(10);
  }
  attachInterrupt(digitalPinToInterrupt(FLOW_SENSOR_PIN), flowSensorISR, FALLING);
  lastReadingTime = millis();
}

void loop()
{
  if (millis() - lastReadingTime >= 1000)
  {
    lastReadingTime += 1000;
    takeReadings();
    saveTotalWaterIfNeeded();
  }
  handleSerialCommands();
  bool tankChanged = isTankFull() != sentTankFull && millis() - lastSentTime >= TANK_CHANGE_DELAY;
  if (sendLine || tankChanged)
  {
    sendLine = false;
    sendSensorData();
  }
  delay(50);
}

// Handler Functions
void takeReadings()
{
  unsigned long pulses = readPulses();
  levelReadings[readingIndex] = readLevel();
  flowReadings[readingIndex] = pulses - lastReadingPulses;
  if (pulses != lastReadingPulses)
  {
    lastFlowTime = millis();
  }
  lastReadingPulses = pulses;
  readingIndex++;
  if (readingIndex >= READINGS)
  {
    readingIndex = 0;
    sendLine = true;
  }
}

void handleSerialCommands()
{
  if (!Serial.available())
  {
    return;
  }
  String command = Serial.readStringUntil('\n');
  JsonDocument json;
  if (deserializeJson(json, command))
  {
    return;
  }
  if (json["CMD"] == "RESET")
  {
    saveTotalWater();
    reset();
  }
  else if (json["CMD"] == "RESETW")
  {
    resetTotalWater();
  }
  else if (json["CMD"] == "EMPTY")
  {
    setCalibration(getLevelVolts(), levelHigh);
  }
  else if (json["CMD"] == "FULL")
  {
    setCalibration(levelLow, getLevelVolts());
  }
  else if (json["CMD"] == "RESETC")
  {
    setCalibration(WATER_LEVEL_SENSOR_LOW, WATER_LEVEL_SENSOR_HIGH);
  }
  else if (json["low"].is<float>())
  {
    setCalibration(json["low"].as<float>(), levelHigh);
  }
  else if (json["high"].is<float>())
  {
    setCalibration(levelLow, json["high"].as<float>());
  }
  else
  {
    int mode = json["mode"].as<int>();
    if (mode >= MODE_AUTO && mode <= MODE_QUEUE)
    {
      EEPROM.update(EEPROM_MODE, mode);
    }
  }
  sendLine = true;
}

void sendSensorData()
{
  sentTankFull = isTankFull();
  lastSentTime = millis();
  JsonDocument json;
  json["tankState"] = sentTankFull ? "F" : "E";
  json["waterLevel"] = getWaterLevel();
  json["dryRun"] = isDryRun() ? "ON" : "OFF";
  json["incomingWaterFlow"] = getWaterFlow();
  json["outsideTemp"] = dht.readTemperature();
  json["outsideHumidity"] = dht.readHumidity();
  json["mode"] = EEPROM.read(EEPROM_MODE);
  json["totalWater"] = getTotalWater();
  json["volts"] = getLevelVolts();
  json["low"] = levelLow;
  json["high"] = levelHigh;
  serializeJson(json, Serial);
  Serial.println();
}

// Total water
// The count is read four bytes at a time, so the interrupt must not change it halfway
unsigned long readPulses()
{
  noInterrupts();
  unsigned long pulses = pulseCount;
  interrupts();
  return pulses;
}

float litres(unsigned long pulses) { return pulses / (FLOW_SENSOR_CALIBRATION_FACTOR * 60.0); }

float getTotalWater() { return savedWater + litres(readPulses() - savedPulses); }

void saveTotalWater()
{
  unsigned long pulses = readPulses();
  savedWater += litres(pulses - savedPulses);
  savedPulses = pulses;
  EEPROM.put(WATER_EEPROM, savedWater);
}

void resetTotalWater()
{
  savedWater = 0;
  savedPulses = readPulses();
  EEPROM.put(WATER_EEPROM, savedWater);
}

// Saves often enough to survive a power cut, and seldom enough not to wear out the EEPROM
void saveTotalWaterIfNeeded()
{
  float unsaved = litres(readPulses() - savedPulses);
  bool stopped = millis() - lastFlowTime >= SAVE_AFTER_STOP_DELAY;
  if (unsaved >= SAVE_EVERY_LITRES || (stopped && unsaved >= SAVE_AFTER_STOP_LITRES))
  {
    saveTotalWater();
  }
}

// Sensor Function Implementations
unsigned int readLevel()
{
  unsigned int sum = 0;
  for (byte i = 0; i < LEVEL_SAMPLES; i++)
  {
    sum += analogRead(WATER_LEVEL_SENSOR_PIN);
  }
  return sum;
}

// The average of the last ten seconds
float getLevelVolts()
{
  unsigned long sum = 0;
  for (byte i = 0; i < READINGS; i++)
  {
    sum += levelReadings[i];
  }
  return sum * REFERENCE_VOLTAGE / ADC_RESOLUTION / READINGS / LEVEL_SAMPLES;
}

float getWaterLevel()
{
  float waterLevel = mapFloat(getLevelVolts(), levelLow, levelHigh, 0.0, 100.0);
  return constrain(waterLevel, 0.0, 100.0);
}

// Level calibration
// Also false for the NaN in a new EEPROM
bool isValidCalibration(float low, float high)
{
  return low >= 0 && high <= REFERENCE_VOLTAGE && high - low >= MIN_LEVEL_RANGE;
}

void loadCalibration()
{
  float low, high;
  EEPROM.get(LEVEL_LOW_EEPROM, low);
  EEPROM.get(LEVEL_HIGH_EEPROM, high);
  if (isValidCalibration(low, high))
  {
    levelLow = low;
    levelHigh = high;
  }
}

// Keeps the old calibration if the new one makes no sense, such as "full" pressed with an empty tank
void setCalibration(float low, float high)
{
  if (!isValidCalibration(low, high))
  {
    return;
  }
  levelLow = low;
  levelHigh = high;
  EEPROM.put(LEVEL_LOW_EEPROM, low);
  EEPROM.put(LEVEL_HIGH_EEPROM, high);
}

// The average of the last ten seconds, in L/min
float getWaterFlow()
{
  unsigned long sum = 0;
  for (byte i = 0; i < READINGS; i++)
  {
    sum += flowReadings[i];
  }
  return sum / (FLOW_SENSOR_CALIBRATION_FACTOR * READINGS);
}

bool isTankFull() { return digitalRead(FLOAT_SWITCH_PIN) == HIGH; }

// LOW, sent as ON, means water is coming in, despite the name. The Home Assistant automations rely on that
bool isDryRun() { return digitalRead(DRY_RUN_PIN) == LOW; }

void reset() { digitalWrite(RESET_PIN, LOW); }

// Interrupt Service Routine
void flowSensorISR() { pulseCount++; }

// Utils
float mapFloat(float x, float in_min, float in_max, float out_min, float out_max)
{
  return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}
