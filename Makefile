PROJ_ROOT	:= ${CURDIR}
DEPEND_DIR	:= ${PROJ_ROOT}/depends
SCRIPT_DIR	:= ${PROJ_ROOT}/scripts
BUILD_DIR	:= ${PROJ_ROOT}/build
INSTALL_DIR	:= ${BUILD_DIR}/install
VELOCT_DIR	:= ${DEPEND_DIR}/veloct

PATH := ${INSTALL_DIR}/bin:${PATH}
.DEFAULT_GOAL := all

force:
	date

clean:
	rm -rf ${BUILD_DIR}

CVA6_HOME	:= ${DEPEND_DIR}/cva6

export CVA6_HOME := ${CVA6_HOME}

YOSYS_HOME	:= ${DEPEND_DIR}/yosys
YOSYS_BIN	:= ${INSTALL_DIR}/bin/yosys
BTOR_NAME_FIX_SCRIPT := ${SCRIPT_DIR}/fix_btor_state_names.py

YOSYS_CFG_STAMP := ${YOSYS_HOME}/Makefile.conf

YOSYS_SRCS := \
    $(wildcard ${YOSYS_HOME}/kernel/*.cc) \
    $(wildcard ${YOSYS_HOME}/passes/cmds/*.cc) \
    ${YOSYS_HOME}/passes/cmds/Makefile.inc

${YOSYS_CFG_STAMP}:
	cd ${YOSYS_HOME} && make PREFIX=${INSTALL_DIR} config-gcc

${YOSYS_BIN}: ${YOSYS_CFG_STAMP} ${YOSYS_SRCS}
	cd ${YOSYS_HOME} && make PREFIX=${INSTALL_DIR} -j$$(nproc)
	cd ${YOSYS_HOME} && make PREFIX=${INSTALL_DIR} install

yosys: ${YOSYS_BIN}

SLANG_HOME	:= ${DEPEND_DIR}/yosys-slang
SLANG_SO	:= ${INSTALL_DIR}/share/yosys/plugins/slang.so

SLANG_SRCS := \
	$(wildcard ${SLANG_HOME}/src/*.cc) \
	$(wildcard ${SLANG_HOME}/src/*.h)

${SLANG_SO}: ${SLANG_SRCS}
	cd ${SLANG_HOME} && make -j$$(nproc)
	cd ${SLANG_HOME} && make install

slang: ${SLANG_SO}

all: ${YOSYS_BIN} ${SLANG_SO}

dump_regs_jg ${BUILD_DIR}/dump_regs_jg.rpt: ${SCRIPT_DIR}/dump_regs_jg.tcl
	DUMP_FILELIST=${SCRIPT_DIR}/CVA6List.f DUMP_TOP=cva6 DUMP_REPORT=${BUILD_DIR}/dump_regs_jg.rpt \
		jaspergold -allow_unsupported_OS -no_gui -fpv ${SCRIPT_DIR}/dump_regs_jg.tcl -proj ${BUILD_DIR}/jg

dump_regs_yosys ${BUILD_DIR}/dump_regs_yosys.rpt: ${YOSYS_BIN} ${SLANG_SO} ${SCRIPT_DIR}/dump_regs_yosys.tcl
	mkdir -p ${BUILD_DIR}
	DUMP_REPORT=${BUILD_DIR}/dump_regs_yosys.rpt \
		${YOSYS_BIN} -m ${SLANG_SO} -c ${SCRIPT_DIR}/dump_regs_yosys.tcl

compare_regs: ${BUILD_DIR}/dump_regs_jg.rpt ${BUILD_DIR}/dump_regs_yosys.rpt
	python3 ${SCRIPT_DIR}/compare_regs.py \
		--jg    ${BUILD_DIR}/dump_regs_jg.rpt --yosys ${BUILD_DIR}/dump_regs_yosys.rpt \
		--strip-yosys-top -o ${BUILD_DIR}/compare_regs.rpt

translate:
	python3 ${SCRIPT_DIR}/translate_reg_cone_expr.py ${BUILD_DIR}/reg_cones -o ${BUILD_DIR}/extract
