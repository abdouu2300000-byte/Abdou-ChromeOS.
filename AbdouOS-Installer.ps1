Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$form = New-Object System.Windows.Forms.Form
$form.Text = "Abdou ChromeOS - Windows Dual-Boot Installer"
$form.Size = New-Object System.Drawing.Size(500, 400)
$form.StartPosition = "CenterScreen"
$form.BackColor = [System.Drawing.Color]::FromArgb(15, 15, 18)
$form.ForeColor = [System.Drawing.Color]::White
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false

$title = New-Object System.Windows.Forms.Label
$title.Text = "Abdou ChromeOS Installer (Alongside Windows)"
$title.Font = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$title.ForeColor = [System.Drawing.Color]::FromArgb(239, 68, 68)
$title.Location = New-Object System.Drawing.Point(20, 15)
$title.AutoSize = $true
$form.Controls.Add($title)

# Drive selector (prefer FAT32 drives)
$lblDrive = New-Object System.Windows.Forms.Label
$lblDrive.Text = "1. Select Target Drive (FAT32 recommended, e.g. F:):"
$lblDrive.Location = New-Object System.Drawing.Point(20, 58)
$lblDrive.AutoSize = $true
$form.Controls.Add($lblDrive)

$cmbDrive = New-Object System.Windows.Forms.ComboBox
$cmbDrive.Location = New-Object System.Drawing.Point(20, 80)
$cmbDrive.Width = 440
$cmbDrive.DropDownStyle = "DropDownList"
Get-WmiObject Win32_LogicalDisk | ForEach-Object {
    $freeGB = [math]::Round($_.FreeSpace / 1GB, 1)
    $fs = $_.FileSystem
    $cmbDrive.Items.Add("$($_.DeviceID)  [$fs - $freeGB GB Free]") | Out-Null
}
if ($cmbDrive.Items.Count -gt 0) { $cmbDrive.SelectedIndex = $cmbDrive.Items.Count - 1 }
$form.Controls.Add($cmbDrive)

# Size selector
$lblSize = New-Object System.Windows.Forms.Label
$lblSize.Text = "2. System Allocation Size:"
$lblSize.Location = New-Object System.Drawing.Point(20, 120)
$lblSize.AutoSize = $true
$form.Controls.Add($lblSize)

$cmbSize = New-Object System.Windows.Forms.ComboBox
$cmbSize.Location = New-Object System.Drawing.Point(20, 142)
$cmbSize.Width = 210
$cmbSize.DropDownStyle = "DropDownList"
@("16 GB (Ultra-Light)", "32 GB (Standard)", "64 GB (Apps & Games)") | ForEach-Object { $cmbSize.Items.Add($_) | Out-Null }
$cmbSize.SelectedIndex = 1
$form.Controls.Add($cmbSize)

# Arch selector
$lblArch = New-Object System.Windows.Forms.Label
$lblArch.Text = "3. Architecture:"
$lblArch.Location = New-Object System.Drawing.Point(250, 120)
$lblArch.AutoSize = $true
$form.Controls.Add($lblArch)

$cmbArch = New-Object System.Windows.Forms.ComboBox
$cmbArch.Location = New-Object System.Drawing.Point(250, 142)
$cmbArch.Width = 210
$cmbArch.DropDownStyle = "DropDownList"
@("64-bit (amd64)", "32-bit (i386)") | ForEach-Object { $cmbArch.Items.Add($_) | Out-Null }
$cmbArch.SelectedIndex = 0
$form.Controls.Add($cmbArch)

# ISO file picker
$lblIso = New-Object System.Windows.Forms.Label
$lblIso.Text = "4. Select Abdou-OS-amd64.iso:"
$lblIso.Location = New-Object System.Drawing.Point(20, 185)
$lblIso.AutoSize = $true
$form.Controls.Add($lblIso)

$txtIso = New-Object System.Windows.Forms.TextBox
$txtIso.Location = New-Object System.Drawing.Point(20, 208)
$txtIso.Width = 350
$form.Controls.Add($txtIso)

$btnBrowse = New-Object System.Windows.Forms.Button
$btnBrowse.Text = "Browse..."
$btnBrowse.Location = New-Object System.Drawing.Point(380, 206)
$btnBrowse.Width = 80
$btnBrowse.BackColor = [System.Drawing.Color]::FromArgb(40, 40, 45)
$btnBrowse.Add_Click({
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "ISO Files (*.iso)|*.iso"
    if ($ofd.ShowDialog() -eq "OK") { $txtIso.Text = $ofd.FileName }
})
$form.Controls.Add($btnBrowse)

# Install button
$btnInstall = New-Object System.Windows.Forms.Button
$btnInstall.Text = "Extract System & Setup Boot Menu Automatically"
$btnInstall.Location = New-Object System.Drawing.Point(20, 265)
$btnInstall.Size = New-Object System.Drawing.Size(440, 46)
$btnInstall.BackColor = [System.Drawing.Color]::FromArgb(220, 38, 38)
$btnInstall.ForeColor = [System.Drawing.Color]::White
$btnInstall.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$btnInstall.Add_Click({
    $isoPath = $txtIso.Text.Trim()
    if (-not (Test-Path $isoPath)) {
        [System.Windows.Forms.MessageBox]::Show("Please select your Abdou-OS-*.iso file first!", "Missing ISO")
        return
    }
    $sel = $cmbDrive.SelectedItem.ToString()
    if ($sel -notmatch "FAT32") {
        $res = [System.Windows.Forms.MessageBox]::Show("Selected drive is not FAT32. Booting works best on a FAT32 partition (like F:). Continue anyway?", "Filesystem Notice", "YesNo")
        if ($res -ne "Yes") { return }
    }
    $drive = $sel.Substring(0, 2)
    $liveDir = "$drive\live"
    if (Test-Path $liveDir) { Remove-Item -Recurse -Force $liveDir }
    New-Item -ItemType Directory -Force -Path $liveDir | Out-Null

    $winrar = @("C:\Program Files\WinRAR\WinRAR.exe", "C:\Program Files (x86)\WinRAR\WinRAR.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    $7z = @("C:\Program Files\7-Zip\7z.exe", "C:\Program Files (x86)\7-Zip\7z.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1

    if ($7z) {
        Start-Process -Wait -FilePath $7z -ArgumentList "x `"$isoPath`" live\* -o$drive\ -y"
    } elseif ($winrar) {
        Start-Process -Wait -FilePath $winrar -ArgumentList "x -y `"$isoPath`" live\* $drive\"
    } else {
        [System.Windows.Forms.MessageBox]::Show("Please install WinRAR or 7-Zip so this tool can extract the ISO automatically.", "Extractor Not Found")
        return
    }

    # Move files from root if WinRAR extracted them outside live\, then normalize exact lowercase names
    if (Test-Path "$drive\LIVE") { Rename-Item "$drive\LIVE" "live" -ErrorAction SilentlyContinue }
    Get-ChildItem "$drive\" -File | ForEach-Object {
        if ($_.Name -imatch "^(FILESYST|INITRD|VMLINUZ)") {
            Move-Item -Force $_.FullName "$drive\live\" -ErrorAction SilentlyContinue
        }
    }
    Get-ChildItem "$drive\live" | ForEach-Object {
        if ($_.Name -imatch "^FILESYST") { Rename-Item $_.FullName "filesystem.squashfs" -ErrorAction SilentlyContinue }
        elseif ($_.Name -imatch "^INITRD") { Rename-Item $_.FullName "initrd" -ErrorAction SilentlyContinue }
        elseif ($_.Name -imatch "^VMLINUZ") { Rename-Item $_.FullName "vmlinuz" -ErrorAction SilentlyContinue }
    }

    # Auto-write C:\NST\menu.lst for NeoGrub
    New-Item -ItemType Directory -Force -Path "C:\NST" | Out-Null
    $menu = @"
title Abdou ChromeOS
find --set-root /live/vmlinuz
kernel /live/vmlinuz boot=live components live-media-path=/live rootdelay=5 nomodeset
initrd /live/initrd
"@
    Set-Content -Path "C:\NST\menu.lst" -Value $menu -Encoding Ascii

    [System.Windows.Forms.MessageBox]::Show(
        "Done! Extracted to $liveDir and configured C:\NST\menu.lst.`n`nMake sure NeoGrub is installed in EasyBCD (only needed once), then Reboot and choose NeoGrub Bootloader -> Abdou OS!",
        "Abdou OS Ready to Boot"
    )
})
$form.Controls.Add($btnInstall)

[void]$form.ShowDialog()
