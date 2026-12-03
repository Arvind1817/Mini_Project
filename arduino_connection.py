import serial
import time

# Connect Arduino
arduino = serial.Serial('COM5', 9600)

time.sleep(2)

print("Milk Adulteration Detection System")
print("Waiting for sensor readings...")

while True:
    try:
        data = arduino.readline().decode('utf-8').strip()

        print(data)

    except Exception as e:
        print("Error:", e)