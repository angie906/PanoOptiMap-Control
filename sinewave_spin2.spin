CON
    _clkfreq = 160_000_000  ' Clock frequency of Propeller 2 (160 MHz)
    DAC_PIN = 16           ' Output pin for DAC
    LUT_SIZE = 256         ' Number of sine wave samples

OBJ
    uart : "FullDuplexSerial"  ' For communication with PC

VAR
    long sine_table[LUT_SIZE]  ' Sine wave lookup table
    long frequency, amplitude  ' Frequency and amplitude variables
    long phase_accum, phase_step
    long index

PUB main
    ' Initialize variables
    frequency := 1000         ' Default frequency (Hz)
    amplitude := 1000        ' Default amplitude (0-2047 for 12-bit DAC)

    ' Initialize UART for communication (115200 baud)
    uart.start(31, 30, 0, 115200)  ' TX=31, RX=30, mode, baudrate

    ' Create sine wave lookup table
    generate_sine_table

    ' Start sine wave generation in a separate cog
    coginit(1, @sine_wave_gen, @frequency)

    ' Handle commands from PC
    repeat
        if uart.rxcheck() > 0
            process_command(uart.rx)

PRI generate_sine_table
    ' Populate the sine wave lookup table

    
    repeat index from 0 to LUT_SIZE - 1
        sine_table[index] := (sin(index * PI * 2 / LUT_SIZE) * 2047.0) + 2048

PRI process_command(cmd)
    ' Process incoming command from PC
    case cmd
        "F": frequency := uart.decimal  ' Change frequency (Hz)
        "A": amplitude := uart.decimal  ' Change amplitude (0-2047)

PRI sine_wave_gen
    ' Generate a sine wave using the DAC
    phase_accum := 0
    repeat
        phase_accum += phase_step
        if phase_accum >= LUT_SIZE << 16
            phase_accum -= LUT_SIZE << 16

        ' Output scaled sine value to DAC
        out_val := (sine_table[phase_accum >> 16] * amplitude) >> 11
        pinwrite(DAC_PIN, out_val)

        waitus(1_000_000 / (frequency * LUT_SIZE))
