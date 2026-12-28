// Including libraries
#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <ESP8266HTTPUpdateServer.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "secrets.h" // copy secrets.example.h to secrets.h and fill it in
// Defining constants
#define FIRMWARE_VERSION "2.2.0"
#define WIFI_HOST_NAME "Water-Tank"
#define UPDATE_PAGE "/update"
#define UPDATE_USER "admin" // its password is UPDATE_PASSWORD in secrets.h: without one, there is no update page
#define MQTT_PORT 1883
#define MQTT_CONNECTION_ID "water_tank_01"
#define SENSOR_EXPIRE_AFTER 60 // seconds without a reading before Home Assistant shows "unavailable"
// Creating objects
WiFiClient wifiClient;
PubSubClient client(wifiClient);
#ifdef UPDATE_PASSWORD
static_assert(sizeof(UPDATE_PASSWORD) > 12, "UPDATE_PASSWORD needs at least 12 characters: with an empty one, anyone could update the ESP-01");
ESP8266WebServer server(80);
ESP8266HTTPUpdateServer updater;
#endif
// Declaring functions
void connectWifi();
void reconnect();
void startUpdatePage();
void handleUpdatePage();
void waitWithUpdatePage(unsigned long ms);
void mqttAutoDiscovery();
void handleIncomingMessage(char *topic, byte *payload, unsigned int length);
void publishSensorData(const char *topic, int value, bool retain = false);
void publishSensorData(const char *topic, float value, bool retain = false);
void publishSensorData(const char *topic, const char *value, bool retain = false);
void publishReading(const char *topic, JsonVariantConst value);
void publishVolts(const char *topic, JsonVariantConst value);
void addDevice(JsonDocument &json);

void setup()
{
  Serial.setRxBufferSize(512); // a line can reach about 210 characters, close to the usual 256
  Serial.begin(115200);
  connectWifi();
  startUpdatePage(); // before MQTT, so a wrong MQTT setting can still be fixed over Wi-Fi
  client.setServer(MQTT_SERVER, MQTT_PORT);
  client.setCallback(handleIncomingMessage);
  client.setBufferSize(1024);
  reconnect();
}

void loop()
{
  if (WiFi.status() != WL_CONNECTED || !client.connected())
  {
    if (WiFi.status() != WL_CONNECTED)
    {
      connectWifi();
    }
    reconnect();
    // Lines that came in meanwhile are old: drop them and wait for the next one
    while (Serial.available())
    {
      Serial.read();
    }
  }
  if (Serial.available())
  {
    String data = Serial.readStringUntil('\n');
    JsonDocument json;
    DeserializationError error = deserializeJson(json, data);
    // Part of a line can still be valid JSON, and its missing readings would be published as 0
    if (!error && json["tankState"].is<const char *>() && json["totalWater"].is<float>())
    {
      publishSensorData("waterTank/tankState", json["tankState"].as<const char *>());
      publishSensorData("waterTank/waterLevel", json["waterLevel"].as<float>());
      publishSensorData("waterTank/dryRun", json["dryRun"].as<const char *>());
      publishSensorData("waterTank/incomingWaterFlow", json["incomingWaterFlow"].as<float>());
      publishReading("waterTank/outsideTemp", json["outsideTemp"]);
      publishReading("waterTank/outsideHumidity", json["outsideHumidity"]);
      publishSensorData("waterTank/mode", json["mode"].as<int>());
      publishSensorData("waterTank/totalWaterUsage", json["totalWater"].as<float>());
      publishVolts("waterTank/levelVolts", json["volts"]);
      publishVolts("waterTank/levelLow", json["low"]);
      publishVolts("waterTank/levelHigh", json["high"]);
    }
  }
  client.loop();
  handleUpdatePage();
  delay(100);
}

void connectWifi()
{
  WiFi.hostname(WIFI_HOST_NAME);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);
  }
}

void reconnect()
{
  while (!client.connected())
  {
    if (client.connect(MQTT_CONNECTION_ID, MQTT_USERNAME, MQTT_PASSWORD))
    {
      delay(1000);
      mqttAutoDiscovery();
    }
    else
    {
      waitWithUpdatePage(5000);
    }
  }
}

// A page on the home network where a new firmware.bin can be uploaded. The ESP-01 restarts with it by itself
void startUpdatePage()
{
#ifdef UPDATE_PASSWORD
  updater.setup(&server, UPDATE_PAGE, UPDATE_USER, UPDATE_PASSWORD);
  server.begin();
#endif
}

void handleUpdatePage()
{
#ifdef UPDATE_PASSWORD
  server.handleClient();
#endif
}

void waitWithUpdatePage(unsigned long ms)
{
  unsigned long start = millis();
  while (millis() - start < ms)
  {
    handleUpdatePage();
    delay(10);
  }
}

void addDevice(JsonDocument &json)
{
  JsonObject deviceObj = json["device"].to<JsonObject>();
  deviceObj["name"] = "Water Tank";
  deviceObj["ids"] = "water_tank_01";
  deviceObj["mf"] = "Shyam Sangeeth";
  deviceObj["mdl"] = "ESP01";
  deviceObj["sw"] = FIRMWARE_VERSION;
  deviceObj["hw"] = "3.0.0";
#ifdef UPDATE_PASSWORD
  deviceObj["cu"] = "http://" + WiFi.localIP().toString() + UPDATE_PAGE; // the "Visit" link in Home Assistant
#endif
}

void mqttAutoDiscovery()
{
  JsonDocument json;
  char buffer[512];
  struct Sensor
  {
    const char *name;
    const char *unique_id;
    const char *state_topic;
    const char *unit;
    const char *device_class;
    bool is_binary_sensor;
  };
  const Sensor sensors[] = {
      {"Tank State", "tank_state", "waterTank/tankState", nullptr, nullptr, false},
      {"Water Level", "water_level", "waterTank/waterLevel", "%", nullptr, false},
      {"Dry Run", "dry_run", "waterTank/dryRun", nullptr, nullptr, true},
      {"Incoming Water Flow", "incoming_water_flow", "waterTank/incomingWaterFlow", "L/min", nullptr, false},
      {"Outside Temperature", "outside_temperature", "waterTank/outsideTemp", "°C", "temperature", false},
      {"Outside Humidity", "outside_humidity", "waterTank/outsideHumidity", "%", "humidity", false},
      {"Mode", "mode", "waterTank/mode", nullptr, nullptr, false},
      {"Total Water Usage", "total_water_usage", "waterTank/totalWaterUsage", "L", "water", false},
      {"Level Sensor Voltage", "level_sensor_voltage", "waterTank/levelVolts", "V", "voltage", false}};
  addDevice(json);
  json["expire_after"] = SENSOR_EXPIRE_AFTER;
  for (const auto &sensor : sensors)
  {
    json["name"] = sensor.name;
    json["unique_id"] = sensor.unique_id;
    json["state_topic"] = sensor.state_topic;
    if (sensor.unit)
      json["unit_of_measurement"] = sensor.unit;
    else
      json.remove("unit_of_measurement");
    if (sensor.device_class)
      json["device_class"] = sensor.device_class;
    else
      json.remove("device_class");
    // Whole numbers are enough for the level: the sensor can't tell 81.2 from 81.8 %
    if (strcmp(sensor.unique_id, "water_level") == 0)
      json["suggested_display_precision"] = 0;
    else
      json.remove("suggested_display_precision");
    if (sensor.is_binary_sensor)
    {
      json["payload_on"] = "ON";
      json["payload_off"] = "OFF";
      serializeJson(json, buffer);
      client.publish(("homeassistant/binary_sensor/" + String(sensor.unique_id) + "/config").c_str(), buffer, true);
    }
    else
    {
      json.remove("payload_on");
      json.remove("payload_off");
      serializeJson(json, buffer);
      client.publish(("homeassistant/sensor/" + String(sensor.unique_id) + "/config").c_str(), buffer, true);
    }
    delay(1);
  }
  json.clear();
  json["name"] = "Mode Control";
  json["unique_id"] = "mode_control";
  json["command_topic"] = "waterTank/mode/set";
  json["state_topic"] = "waterTank/mode";
  json["min"] = 100;
  json["max"] = 102;
  json["mode"] = "box";
  serializeJson(json, buffer);
  // It used to be a button, which could only send "PRESS": an empty message removes that one
  client.publish("homeassistant/button/waterTank/mode/config", "", true);
  client.publish("homeassistant/number/waterTank/mode/config", buffer, true);
  delay(1);
  json.clear();
  json["name"] = "Command Control";
  json["unique_id"] = "command_control";
  json["command_topic"] = "waterTank/command/set";
  serializeJson(json, buffer);
  client.publish("homeassistant/text/waterTank/command/config", buffer, true);
  delay(1);
  // Level calibration: on the device's page in Home Assistant, under Configuration
  struct Voltage
  {
    const char *name;
    const char *id;
    const char *state_topic;
    const char *command_topic;
  };
  const Voltage voltages[] = {
      {"Empty Tank Voltage", "empty_tank_voltage", "waterTank/levelLow", "waterTank/levelLow/set"},
      {"Full Tank Voltage", "full_tank_voltage", "waterTank/levelHigh", "waterTank/levelHigh/set"}};
  for (const auto &voltage : voltages)
  {
    json.clear();
    addDevice(json);
    json["name"] = voltage.name;
    json["unique_id"] = voltage.id;
    json["state_topic"] = voltage.state_topic;
    json["command_topic"] = voltage.command_topic;
    json["min"] = 0;
    json["max"] = 5;
    json["step"] = 0.001;
    json["mode"] = "box";
    json["unit_of_measurement"] = "V";
    json["entity_category"] = "config";
    serializeJson(json, buffer);
    client.publish(("homeassistant/number/waterTank/" + String(voltage.id) + "/config").c_str(), buffer, true);
    delay(1);
  }
  struct Button
  {
    const char *name;
    const char *id;
    const char *command;
  };
  const Button buttons[] = {
      {"Tank Is Empty Now", "tank_is_empty_now", "EMPTY"},
      {"Tank Is Full Now", "tank_is_full_now", "FULL"},
      {"Reset Level Calibration", "reset_level_calibration", "RESETC"}};
  for (const auto &button : buttons)
  {
    json.clear();
    addDevice(json);
    json["name"] = button.name;
    json["unique_id"] = button.id;
    json["command_topic"] = "waterTank/command/set";
    json["payload_press"] = button.command;
    json["entity_category"] = "config";
    serializeJson(json, buffer);
    client.publish(("homeassistant/button/waterTank/" + String(button.id) + "/config").c_str(), buffer, true);
    delay(1);
  }
  client.subscribe("waterTank/mode/set");
  client.subscribe("waterTank/command/set");
  client.subscribe("waterTank/levelLow/set");
  client.subscribe("waterTank/levelHigh/set");
  delay(1);
}

void handleIncomingMessage(char *topic, byte *payload, unsigned int length)
{
  String topicStr = String(topic);
  String message = "";
  for (unsigned int i = 0; i < length; i++)
  {
    message += (char)payload[i];
  }
  JsonDocument json;
  if (topicStr == "waterTank/mode/set")
  {
    json["mode"] = message.toInt();
  }
  else if (topicStr == "waterTank/levelLow/set")
  {
    json["low"] = message.toFloat();
  }
  else if (topicStr == "waterTank/levelHigh/set")
  {
    json["high"] = message.toFloat();
  }
  else if (topicStr == "waterTank/command/set")
  {
    message.toUpperCase();
    json["CMD"] = message;
  }
  else
  {
    return;
  }
  serializeJson(json, Serial);
  Serial.println();
}

void publishSensorData(const char *topic, int value, bool retain)
{
  client.publish(topic, String(value).c_str(), retain);
}

void publishSensorData(const char *topic, const char *value, bool retain)
{
  client.publish(topic, value, retain);
}

void publishSensorData(const char *topic, float value, bool retain)
{
  client.publish(topic, String(value).c_str(), retain);
}

// For readings that can fail: the Nano sends null, and "None" makes Home Assistant show "unknown"
void publishReading(const char *topic, JsonVariantConst value)
{
  if (value.isNull())
    publishSensorData(topic, "None");
  else
    publishSensorData(topic, value.as<float>());
}

// The level sensor's voltages need three decimals: 0.01 V is already 3 % of the tank
void publishVolts(const char *topic, JsonVariantConst value)
{
  if (!value.isNull())
    client.publish(topic, String(value.as<float>(), 3).c_str());
}
