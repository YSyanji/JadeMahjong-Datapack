$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$sheet = New-Object System.Drawing.Bitmap(1088,192)
$g = [Drawing.Graphics]::FromImage($sheet)
try {
    foreach ($i in 0..33) {
        $image = [Drawing.Image]::FromFile("$PWD\build\source\resources\assets\jade_mahjong\textures\item\tile_$i.png")
        try {
            $dest = [Drawing.Rectangle]::new(($i%17)*64,[int][Math]::Floor($i/17)*96,64,96)
            $g.DrawImage($image,$dest,0,0,64,96,[Drawing.GraphicsUnit]::Pixel)
        } finally { $image.Dispose() }
    }
    $sheet.Save("$PWD\build\resources\assets\jade_mahjong\textures\font\river.png",[Drawing.Imaging.ImageFormat]::Png)
} finally { $g.Dispose(); $sheet.Dispose() }
