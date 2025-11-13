$(document).ready(function(){
	
	// On clicking links in navbar.
 	$(".nav a").on("click", function(){
 		// find all li with class active (always 1) and remove the class.
   		$(".nav").find(".active").removeClass("active");

   		// The parent on the clicked link is always a li element. Set class
   		// 'active' to that element.
   		$(this).parent().addClass("active");
	});
	
	$(".page_is a").on("click", function(){
		$(".page_is").find(".page_is_active").removeClass("page_is_active");
		$(this).addClass("page_is_active");
		console.log('changing');
	});

	function default_view(){
	    var date_is = new Date;
	    var today = date_is.getDate();
	    var month = date_is.getMonth() + 1;  // January is (month) at index 0 in javascript!
	    var year = date_is.getFullYear();

	    if ( today < 10 ){
	        today = '0' + today; // add 0 prefix if date is less tnan 10.
	    }

	    if ( month < 10 ){
	        month = '0' + month;
	    }

	    date_str = year + "-" + month + "-" + today;

	    tday = new Date();
	    var yesterday = new Date(tday);
	    var day_is = tday.getDay();

	    if ( day_is == 1 ){
	        yesterday.setDate(tday.getDate() - 2); // get saturday date if today is Monday.
	    }else{
	        yesterday.setDate(tday.getDate() - 1); // else get yesterday's date.
	    }

	    var yday = yesterday.getDate();
	    var ydmonth = yesterday.getMonth() + 1;
	    var ydyear = yesterday.getFullYear();

	     if ( yday < 10 ){
	        yday = '0' + yday; // add 0 prefix if date is less tnan 10.
	    }

	    if ( ydmonth < 10 ){
	        ydmonth = '0' + ydmonth;
	    }

	    y_date_str = ydyear + "-" + ydmonth + "-" + yday;

	    $('#id_start').val(y_date_str);
	    $('#id_end').val(date_str);
	}

	$(function(){
    	$( ".datepicker" ).datepicker({
    		dateFormat: "yy-mm-dd",
    	});
  	});

	//default_view();

	$(".nav a").on("click", function(){
	   $(".nav").find(".active").removeClass("active");
	   $(this).parent().addClass("active");
	});

	$("#get_csv").on("click", function(){
		// Helper function to sanitize null/undefined values
		var sanitize = function(val) {
			return (val === null || val === undefined || val === "undefined") ? "" : val;
		};
		
		var name = sanitize($("#id_name").val());
		var team = sanitize($("#id_team").val());
		var projet = sanitize($('#id_projet').val());
		var user = sanitize($('#id_user').val());
		var job = sanitize($('#id_job').val());
		var référence = sanitize($('#id_référence').val());
		var start = sanitize($('#id_start').val());
		var end = sanitize($('#id_end').val());
		var client = sanitize($("#id_client").val());
		var category = sanitize($("#id_category").val());
		var version = sanitize($("#id_version").val());
		var code_affaire = sanitize($("#id_code_affaire").val());
		var company = sanitize($("#id_company").val());
		var quote_issuer = sanitize($("#id_quote_issuer").val());

		//build get request.
		var data = "name="+name+"&project="+projet+"&user="+user;
		data += "&job="+job+"&ref="+référence+"&start="+start;
		data += "&end="+end+"&client="+client+"&category="+category;
		data += "&version="+version+"&team="+team+"&company="+company;
		data += "&code_affaire="+code_affaire+"&quote_issuer="+quote_issuer;

		// pass data to csv generation link.
		location.href = "/csv?" + data;
	});

	// Ajax causes a bug when logout from django-admin page if django-admin
	// is open in another tab.
	function do_ajax(page=1){
		console.log($("#id_company").val());
		$("#hidden").slideDown();
		$.ajax({
			url: '/reports/',
			type: 'post',
			traditional: true,
			data: {
				name: $('#id_name').val(),
				team: $("#id_team").val(),
				projet: $('#id_projet').val(),
				user: $('#id_user').val(),
				job: $('#id_job').val(),
				référence: $('#id_référence').val(),
				start: $('#id_start').val(),
				end: $('#id_end').val(),
				client: $("#id_client").val(),
				category: $("#id_category").val(),
				version: $("#id_version").val(),
				code_affaire: $("#id_code_affaire").val(),
				company: $("#id_company").val(),
				quote_issuer: $("#id_quote_issuer").val(),
				page: page,
				csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
			},
			success: function(data){
				$('#ajax_content').html(data);
				$("#hidden").slideUp();
		}});
	};
	
	$(".page_is").on("click", function(){
		var page = $(this).text();
		$('#id_name').val('');
		$('#id_team').val('');
		$('#id_projet').val('');
		$('#id_user').val('');
		$('#id_job').val('');
		$('#id_référence').val('');
		$('#id_client').val('');
		$('#id_category').val('');
		$('#id_version').val('');
		$('#id_code_affaire').val('');
		$('#id_company').val('');
		$('#id_quote_issuer').val('');
		do_ajax(page);
		$("#current_page").html("[ " + page + " ]");
	});

	$(document).keypress(function(e){
	   	if(e.which == 13)
	   	{	   		
	        do_ajax();
	    }
    });

    $("table").stickyTableHeaders();
})
