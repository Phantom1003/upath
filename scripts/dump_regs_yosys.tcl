set TOP         cva6
set REPORT_FILE /home/phantom/project/upath/build/yosys_regs.rpt
set FILELIST    /home/phantom/project/upath/scripts/CVA6List.f
set TRACE_FILTER ""

proc _estr {var default} {
    if {[info exists ::env($var)] && $::env($var) ne ""} {
        return [string trim $::env($var)]
    }
    return $default
}

set TOP         [_estr DUMP_TOP      $TOP]
set REPORT_FILE [_estr DUMP_REPORT   $REPORT_FILE]
set FILELIST    [_estr DUMP_FILELIST $FILELIST]
set TRACE_FILTER [_estr DUMP_TRACE   $TRACE_FILTER]

yosys read_slang --no-proc --top $TOP -f $FILELIST
# --keep-hierarchy

# yosys setundef -zero

yosys opt_clean -purge

yosys dump_regs -top $TOP -o $REPORT_FILE

yosys write_verilog -noattr build/$TOP.v
