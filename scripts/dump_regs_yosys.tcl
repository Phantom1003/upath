set TOP         cva6
set REPORT_FILE /home/phantom/project/upath/build/yosys_regs.rpt
set FILELIST    /home/phantom/project/upath/scripts/CVA6List.f
set CONE_DIR    /home/phantom/project/upath/build/reg_cones

proc _estr {var default} {
    if {[info exists ::env($var)] && $::env($var) ne ""} {
        return [string trim $::env($var)]
    }
    return $default
}

set TOP         [_estr DUMP_TOP      $TOP]
set REPORT_FILE [_estr DUMP_REPORT   $REPORT_FILE]
set FILELIST    [_estr DUMP_FILELIST $FILELIST]
set CONE_DIR    [_estr DUMP_CONE_DIR $CONE_DIR]

proc _parse_regs {report_file top} {
    set regs {}
    set fh [open $report_file r]
    while {[gets $fh line] >= 0} {
        set line [string trim $line]
        if {$line eq ""} { continue }
        if {[string match "Top *" $line]} { continue }
        if {[string match "Total *" $line]} { continue }
        if {[string match "====*" $line]} { continue }

        set reg_name $line
        if {[regexp {^(.*)\[[0-9]+:0\]$} $reg_name -> reg_base]} {
            set reg_name $reg_base
        }

        if {[string first "${top}." $reg_name] == 0} {
            set reg_name [string range $reg_name [expr {[string length $top] + 1}] end]
        }

        lappend regs $reg_name
    }
    close $fh
    return $regs
}

proc _read_stat_metrics {stat_file} {
    set metrics [dict create \
        wires 0 \
        wire_bits 0 \
        public_wires 0 \
        public_wire_bits 0 \
        memories 0 \
        memory_bits 0 \
        processes 0 \
        cells 0]

    set fh [open $stat_file r]
    while {[gets $fh line] >= 0} {
        if {[regexp {^\s*Number of wires:\s+([0-9]+)$} $line -> value]} {
            dict set metrics wires $value
            continue
        }
        if {[regexp {^\s*Number of wire bits:\s+([0-9]+)$} $line -> value]} {
            dict set metrics wire_bits $value
            continue
        }
        if {[regexp {^\s*Number of public wires:\s+([0-9]+)$} $line -> value]} {
            dict set metrics public_wires $value
            continue
        }
        if {[regexp {^\s*Number of public wire bits:\s+([0-9]+)$} $line -> value]} {
            dict set metrics public_wire_bits $value
            continue
        }
        if {[regexp {^\s*Number of memories:\s+([0-9]+)$} $line -> value]} {
            dict set metrics memories $value
            continue
        }
        if {[regexp {^\s*Number of memory bits:\s+([0-9]+)$} $line -> value]} {
            dict set metrics memory_bits $value
            continue
        }
        if {[regexp {^\s*Number of processes:\s+([0-9]+)$} $line -> value]} {
            dict set metrics processes $value
            continue
        }
        if {[regexp {^\s*Number of cells:\s+([0-9]+)$} $line -> value]} {
            dict set metrics cells $value
            continue
        }
    }
    close $fh
    return $metrics
}

proc _format_stat_metrics {metrics} {
    return [format {cells=%s,wires=%s,wire_bits=%s,public_wires=%s,public_wire_bits=%s,memories=%s,memory_bits=%s,processes=%s} \
        [dict get $metrics cells] \
        [dict get $metrics wires] \
        [dict get $metrics wire_bits] \
        [dict get $metrics public_wires] \
        [dict get $metrics public_wire_bits] \
        [dict get $metrics memories] \
        [dict get $metrics memory_bits] \
        [dict get $metrics processes]]
}

proc _collect_stat_metrics {top sel_name stat_file} {
    yosys cd $top
    file delete -force $stat_file
    yosys tee -q -o $stat_file stat @$sel_name
    set metrics [_read_stat_metrics $stat_file]
    file delete -force $stat_file
    return $metrics
}

proc _dump_reg_cone {top reg_name cone_dir cone_index cone_total manifest_chan} {
    set short_name [format "reg_%05d" $cone_index]
    set sel_name "cone_${short_name}"
    set out_file [file join $cone_dir "${short_name}.il"]
    set tmp_file "${out_file}.tmp"
    set stat_file [file join $cone_dir "${short_name}.stat.tmp"]
    set cone_pattern {%ci*:-t:$*ff*}
    set reg_sel "w:$reg_name"
    set pct [expr {int((100.0 * $cone_index) / $cone_total)}]

    puts [format {dump_regs_yosys: [%d/%d] %3d%% %s -> %s} $cone_index $cone_total $pct $reg_name $out_file]
    yosys cd $top
    yosys select -clear
    yosys select -set $sel_name $reg_sel $cone_pattern
    yosys select -assert-any @$sel_name

    set metrics [_collect_stat_metrics $top $sel_name $stat_file]

    file delete -force $tmp_file
    yosys dump -o $tmp_file @$sel_name
    file rename -force $tmp_file $out_file
    puts $manifest_chan "${short_name}.il\t$reg_name\t[_format_stat_metrics $metrics]"
    flush $manifest_chan
}

yosys read_slang --no-proc --top $TOP -f $FILELIST
yosys setundef -zero
yosys proc

yosys opt_expr
yosys opt_muxtree
yosys opt_reduce
yosys opt_expr

yosys dump_regs -top $TOP -o $REPORT_FILE
yosys write_verilog -noattr build/$TOP.v

file delete -force $CONE_DIR
file mkdir $CONE_DIR
set manifest_file [file join $CONE_DIR "manifest.tsv"]
set manifest_chan [open $manifest_file w]
fconfigure $manifest_chan -buffering line
puts $manifest_chan "file\tregister\tstat"
set reg_list [_parse_regs $REPORT_FILE $TOP]
set cone_total [llength $reg_list]
set cone_index 0
foreach reg_name $reg_list {
    incr cone_index
    _dump_reg_cone $TOP $reg_name $CONE_DIR $cone_index $cone_total $manifest_chan
}
close $manifest_chan
