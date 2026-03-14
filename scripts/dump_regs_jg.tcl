# dump_regs.tcl
# JasperGold TCL script: dump all registers with their bit width.
#
# Output format (one line per register):
#   <name>[W-1:0]
#
# Usage:
#   jaspergold -allow_unsupported_OS -no_gui -fpv dump_regs.tcl -proj tmp_dump_regs
#   make dump_regs
#
# Environment variables:
#   DUMP_TOP     Top-level module for elaborate          (default: cva6)
#   DUMP_REPORT  Output file                             (default: dump_regs.rpt)
#   DUMP_DEBUG   Enable debug output                     (default: 0)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


set TOP         cva6
set REPORT_FILE dump_regs.rpt
set DEBUG       0
set FILELIST    scripts/CVA6List.f

proc _estr {var default} {
    if {[info exists ::env($var)] && $::env($var) ne ""} { return [string trim $::env($var)] }
    return $default
}
proc _eint {var default} {
    if {[info exists ::env($var)] && [string is integer -strict $::env($var)]} {
        return [expr {int($::env($var))}]
    }
    return $default
}

set TOP         [_estr DUMP_TOP    $TOP]
set REPORT_FILE [_estr DUMP_REPORT $REPORT_FILE]
set DEBUG       [_eint DUMP_DEBUG  $DEBUG]
set FILELIST    [_estr DUMP_FILELIST $FILELIST]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

proc dbg {msg} {
    global DEBUG
    if {$DEBUG} { puts "\[DBG\] $msg" }
}

# Bit width as an integer string, or "".
proc sig_width {sig} {
    if {[catch {get_signal_info -width $sig} w]} { return "" }
    if {[regexp {^(\d+)} $w -> n]} { return $n }
    return $w
}

# Return sorted unique register list.
proc get_all_regs {} {
    if {[catch {get_design_info -list flop -silent} r]} { set r {} }
    if {[llength $r] > 0} {
        dbg "Got [llength $r] regs"
        return [lsort -dictionary -unique $r]
    }
    puts "WARNING: Could not retrieve register list."
    return {}
}

# Expand ranged index tokens, e.g. a[1:2] -> {a[1] a[2]}.
proc expand_reg_name {name} {
    set queue [list $name]
    set out {}

    while {[llength $queue] > 0} {
        set cur [lindex $queue 0]
        set queue [lrange $queue 1 end]

        if {[regexp {^(.*)\[(-?\d+):(-?\d+)\](.*)$} $cur -> pre hi lo post]} {
            set step -1
            if {$hi < $lo} { set step 1 }

            for {set i $hi} {$i != [expr {$lo + $step}]} {incr i $step} {
                lappend queue "${pre}\[$i\]${post}"
            }
            continue
        }

        lappend out $cur
    }

    return $out
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

analyze -sv17 -f $FILELIST
elaborate -top $TOP

set regs [get_all_regs]

set expanded_regs {}
foreach reg $regs {
    foreach expanded [expand_reg_name $reg] {
        lappend expanded_regs $expanded
    }
}

set total [llength $expanded_regs]
puts "Registers found: $total  →  $REPORT_FILE"

set fd [open $REPORT_FILE w]
puts $fd "Top   : $TOP"
puts $fd "Total : $total"
puts $fd [string repeat "=" 72]
puts $fd ""

foreach reg $expanded_regs {
    set width [sig_width $reg]

    set wtag ""
    if {$width ne "" && [string is integer -strict $width] && $width > 1} {
        set wtag "\[[expr {$width - 1}]:0\]"
    }

    puts $fd "${reg}${wtag}"
}

puts $fd ""
puts $fd [string repeat "=" 72]
puts $fd "Total: $total register(s)"
close $fd
puts "Done."
exit
